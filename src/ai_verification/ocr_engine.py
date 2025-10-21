"""
OCR Engine for KYC Document Text Extraction

This module provides OCR (Optical Character Recognition) capabilities
for extracting text from various document types.
"""

import cv2
import numpy as np
import pytesseract
from typing import Dict, List, Optional, Tuple, Any
import logging
import re
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class OCREngine:
    """
    OCR Engine for extracting text from documents using Tesseract.
    """
    
    def __init__(self, tesseract_path: Optional[str] = None, language: str = 'eng'):
        """
        Initialize OCR engine.
        
        Args:
            tesseract_path: Path to Tesseract executable (if not in PATH)
            language: Language code for OCR (default: English)
        """
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        self.language = language
        self.confidence_threshold = 30  # Minimum confidence for text detection
        
        # Document-specific configurations
        self.document_configs = {
            'passport': {
                'psm': 6,  # Uniform block of text
                'oem': 3,  # Default OCR Engine Mode
                'patterns': {
                    'mrz': r'[A-Z0-9<]{44}',  # Machine Readable Zone
                    'passport_number': r'[A-Z0-9]{6,9}',
                    'date': r'\d{2}[-/]\d{2}[-/]\d{4}',
                }
            },
            'driver_license': {
                'psm': 6,
                'oem': 3,
                'patterns': {
                    'license_number': r'[A-Z0-9]{8,12}',
                    'date': r'\d{2}[-/]\d{2}[-/]\d{4}',
                    'class': r'CLASS\s*[A-Z]',
                }
            },
            'national_id': {
                'psm': 6,
                'oem': 3,
                'patterns': {
                    'id_number': r'\d{9,12}',
                    'date': r'\d{2}[-/]\d{2}[-/]\d{4}',
                }
            }
        }
    
    def extract_text(self, image_path: str, document_type: str = 'unknown') -> Dict[str, Any]:
        """
        Extract text from document image.
        
        Args:
            image_path: Path to the image file
            document_type: Type of document for optimized extraction
            
        Returns:
            Dictionary containing extracted text and metadata
        """
        try:
            # Load image
            img = cv2.imread(image_path)
            if img is None:
                return {
                    'success': False,
                    'error': 'Could not load image'
                }
            
            # Get OCR configuration for document type
            config = self._get_ocr_config(document_type)
            
            # Preprocess image for better OCR
            processed_img = self._preprocess_for_ocr(img)
            
            # Extract text with confidence scores
            text_data = pytesseract.image_to_data(
                processed_img,
                config=config,
                output_type=pytesseract.Output.DICT,
                lang=self.language
            )
            
            # Process OCR results
            extracted_text = self._process_ocr_results(text_data)
            
            # Extract structured data based on document type
            structured_data = self._extract_structured_data(extracted_text['text'], document_type)
            
            return {
                'success': True,
                'extracted_text': extracted_text,
                'structured_data': structured_data,
                'document_type': document_type,
                'confidence_score': extracted_text['avg_confidence']
            }
            
        except Exception as e:
            logger.error(f"OCR extraction error for {image_path}: {str(e)}")
            return {
                'success': False,
                'error': f'OCR extraction failed: {str(e)}'
            }
    
    def _get_ocr_config(self, document_type: str) -> str:
        """Get Tesseract configuration for specific document type."""
        if document_type in self.document_configs:
            config = self.document_configs[document_type]
            return f"--psm {config['psm']} --oem {config['oem']}"
        else:
            return "--psm 6 --oem 3"  # Default configuration
    
    def _preprocess_for_ocr(self, img: np.ndarray) -> np.ndarray:
        """
        Preprocess image for optimal OCR performance.
        
        Args:
            img: Input image
            
        Returns:
            Preprocessed image
        """
        # Convert to grayscale
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img.copy()
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Morphological operations to clean up text
        kernel = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def _process_ocr_results(self, text_data: Dict) -> Dict[str, Any]:
        """
        Process raw OCR results and filter by confidence.
        
        Args:
            text_data: Raw OCR data from Tesseract
            
        Returns:
            Processed text data
        """
        filtered_text = []
        word_confidences = []
        
        for i in range(len(text_data['text'])):
            confidence = int(text_data['conf'][i])
            text = text_data['text'][i].strip()
            
            # Filter by confidence and non-empty text
            if confidence > self.confidence_threshold and text:
                filtered_text.append({
                    'text': text,
                    'confidence': confidence,
                    'bbox': {
                        'x': text_data['left'][i],
                        'y': text_data['top'][i],
                        'width': text_data['width'][i],
                        'height': text_data['height'][i]
                    }
                })
                word_confidences.append(confidence)
        
        # Calculate overall confidence
        avg_confidence = np.mean(word_confidences) if word_confidences else 0
        
        # Combine all text
        full_text = ' '.join([item['text'] for item in filtered_text])
        
        return {
            'text': full_text,
            'words': filtered_text,
            'avg_confidence': float(avg_confidence),
            'word_count': len(filtered_text)
        }
    
    def _extract_structured_data(self, text: str, document_type: str) -> Dict[str, Any]:
        """
        Extract structured data based on document type patterns.
        
        Args:
            text: Extracted text from OCR
            document_type: Type of document
            
        Returns:
            Dictionary with structured data fields
        """
        structured_data = {}
        
        if document_type in self.document_configs:
            patterns = self.document_configs[document_type]['patterns']
            
            for field_name, pattern in patterns.items():
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    structured_data[field_name] = matches[0] if len(matches) == 1 else matches
        
        # Common fields for all documents
        structured_data.update(self._extract_common_fields(text))
        
        return structured_data
    
    def _extract_common_fields(self, text: str) -> Dict[str, Any]:
        """Extract common fields present in most documents."""
        common_data = {}
        
        # Extract names (basic pattern)
        name_patterns = [
            r'(?:NAME|NOMBRE|NOM)\s*:?\s*([A-Z][A-Z\s]{2,})',
            r'([A-Z][a-z]+\s+[A-Z][a-z]+)',  # First Last name pattern
        ]
        
        for pattern in name_patterns:
            matches = re.findall(pattern, text)
            if matches:
                common_data['name'] = matches[0] if isinstance(matches[0], str) else matches[0][0]
                break
        
        # Extract dates
        date_patterns = [
            r'(?:DOB|BIRTH|NACIMIENTO)\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{4})',
            r'(?:EXP|EXPIRY|EXPIRES)\s*:?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{4})',
            r'(\d{1,2}[-/]\d{1,2}[-/]\d{4})',
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            dates.extend(matches)
        
        if dates:
            common_data['dates'] = list(set(dates))  # Remove duplicates
        
        # Extract numbers (ID numbers, license numbers, etc.)
        number_patterns = [
            r'(?:ID|NUMBER|NUMERO)\s*:?\s*([A-Z0-9]{6,})',
            r'([A-Z0-9]{8,12})',  # General alphanumeric IDs
        ]
        
        numbers = []
        for pattern in number_patterns:
            matches = re.findall(pattern, text)
            numbers.extend(matches)
        
        if numbers:
            common_data['numbers'] = list(set(numbers))
        
        return common_data
    
    def extract_machine_readable_zone(self, image_path: str) -> Dict[str, Any]:
        """
        Extract Machine Readable Zone (MRZ) from passport or ID card.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing MRZ data
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                return {'success': False, 'error': 'Could not load image'}
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Find the MRZ region (typically at the bottom)
            height, width = gray.shape
            mrz_region = gray[int(height * 0.7):height, :]  # Bottom 30% of image
            
            # Preprocess MRZ region
            mrz_processed = self._preprocess_mrz(mrz_region)
            
            # Extract text with specific MRZ configuration
            mrz_config = "--psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"
            mrz_text = pytesseract.image_to_string(mrz_processed, config=mrz_config, lang='eng')
            
            # Parse MRZ data
            mrz_data = self._parse_mrz(mrz_text)
            
            return {
                'success': True,
                'mrz_text': mrz_text,
                'mrz_data': mrz_data
            }
            
        except Exception as e:
            logger.error(f"MRZ extraction error for {image_path}: {str(e)}")
            return {
                'success': False,
                'error': f'MRZ extraction failed: {str(e)}'
            }
    
    def _preprocess_mrz(self, mrz_region: np.ndarray) -> np.ndarray:
        """Preprocess MRZ region for better OCR accuracy."""
        # Apply strong contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(mrz_region)
        
        # Apply binary thresholding
        _, thresh = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Morphological operations to clean up
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def _parse_mrz(self, mrz_text: str) -> Dict[str, Any]:
        """
        Parse Machine Readable Zone text into structured data.
        
        Args:
            mrz_text: Raw MRZ text from OCR
            
        Returns:
            Parsed MRZ data
        """
        mrz_data = {}
        lines = [line.strip() for line in mrz_text.split('\n') if line.strip()]
        
        # Basic MRZ parsing (simplified)
        if len(lines) >= 2:
            # First line typically contains document type and issuing country
            first_line = lines[0]
            if len(first_line) >= 2:
                mrz_data['document_type'] = first_line[0] if first_line[0] in 'PNIV' else 'Unknown'
                mrz_data['issuing_country'] = first_line[2:5] if len(first_line) >= 5 else 'Unknown'
            
            # Second line contains personal data
            if len(lines) > 1:
                second_line = lines[1]
                # Extract passport number (first 9 characters)
                if len(second_line) >= 9:
                    mrz_data['document_number'] = second_line[:9].replace('<', '')
                
                # Extract other fields based on MRZ format
                # This is a simplified parsing - full MRZ parsing requires more complex logic
                
        return mrz_data
    
    def batch_extract(self, image_paths: List[str], document_type: str = 'unknown') -> List[Dict[str, Any]]:
        """
        Extract text from multiple images in batch.
        
        Args:
            image_paths: List of image file paths
            document_type: Type of documents
            
        Returns:
            List of extraction results
        """
        results = []
        
        for image_path in image_paths:
            result = self.extract_text(image_path, document_type)
            result['image_path'] = image_path
            results.append(result)
        
        return results
    
    def get_text_regions(self, image_path: str) -> Dict[str, Any]:
        """
        Get bounding boxes for all text regions in the image.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing text regions and their locations
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                return {'success': False, 'error': 'Could not load image'}
            
            # Preprocess image
            processed_img = self._preprocess_for_ocr(img)
            
            # Get text regions with bounding boxes
            text_data = pytesseract.image_to_data(
                processed_img,
                output_type=pytesseract.Output.DICT,
                lang=self.language
            )
            
            regions = []
            for i in range(len(text_data['text'])):
                confidence = int(text_data['conf'][i])
                text = text_data['text'][i].strip()
                
                if confidence > self.confidence_threshold and text:
                    regions.append({
                        'text': text,
                        'confidence': confidence,
                        'bbox': {
                            'x': text_data['left'][i],
                            'y': text_data['top'][i],
                            'width': text_data['width'][i],
                            'height': text_data['height'][i]
                        }
                    })
            
            return {
                'success': True,
                'regions': regions,
                'region_count': len(regions)
            }
            
        except Exception as e:
            logger.error(f"Text region detection error for {image_path}: {str(e)}")
            return {
                'success': False,
                'error': f'Text region detection failed: {str(e)}'
            }


# Example usage
if __name__ == "__main__":
    ocr_engine = OCREngine()
    
    # Test text extraction
    result = ocr_engine.extract_text("sample_passport.png", "passport")
    print("OCR Result:", json.dumps(result, indent=2))
    
    # Test MRZ extraction
    mrz_result = ocr_engine.extract_machine_readable_zone("sample_passport.png")
    print("MRZ Result:", json.dumps(mrz_result, indent=2))