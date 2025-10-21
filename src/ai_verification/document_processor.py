"""
Document Processor for KYC Verification System

This module handles document preprocessing, validation, and format conversion
for AI-powered KYC verification.
"""

import os
import cv2
import numpy as np
from PIL import Image
import PyPDF2
from typing import Dict, List, Optional, Tuple
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Handles document preprocessing and validation for KYC verification.
    """
    
    SUPPORTED_FORMATS = {'.pdf', '.jpg', '.jpeg', '.png'}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    MIN_IMAGE_SIZE = (100, 100)
    MAX_IMAGE_SIZE = (4000, 4000)
    
    def __init__(self, output_dir: str = "data/processed"):
        """
        Initialize the document processor.
        
        Args:
            output_dir: Directory to save processed documents
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def validate_document(self, file_path: str) -> Dict[str, any]:
        """
        Validate uploaded document for processing.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dictionary containing validation results
        """
        file_path = Path(file_path)
        
        validation_result = {
            'is_valid': False,
            'errors': [],
            'warnings': [],
            'file_info': {}
        }
        
        try:
            # Check if file exists
            if not file_path.exists():
                validation_result['errors'].append("File does not exist")
                return validation_result
            
            # Check file size
            file_size = file_path.stat().st_size
            if file_size > self.MAX_FILE_SIZE:
                validation_result['errors'].append(
                    f"File size ({file_size} bytes) exceeds maximum ({self.MAX_FILE_SIZE} bytes)"
                )
                return validation_result
            
            # Check file format
            file_extension = file_path.suffix.lower()
            if file_extension not in self.SUPPORTED_FORMATS:
                validation_result['errors'].append(
                    f"Unsupported file format: {file_extension}"
                )
                return validation_result
            
            # Store file info
            validation_result['file_info'] = {
                'name': file_path.name,
                'size': file_size,
                'extension': file_extension,
                'path': str(file_path)
            }
            
            # Format-specific validation
            if file_extension == '.pdf':
                pdf_validation = self._validate_pdf(file_path)
                validation_result['errors'].extend(pdf_validation['errors'])
                validation_result['warnings'].extend(pdf_validation['warnings'])
                validation_result['file_info'].update(pdf_validation['info'])
            else:
                image_validation = self._validate_image(file_path)
                validation_result['errors'].extend(image_validation['errors'])
                validation_result['warnings'].extend(image_validation['warnings'])
                validation_result['file_info'].update(image_validation['info'])
            
            # Set validity
            validation_result['is_valid'] = len(validation_result['errors']) == 0
            
        except Exception as e:
            logger.error(f"Error validating document {file_path}: {str(e)}")
            validation_result['errors'].append(f"Validation error: {str(e)}")
        
        return validation_result
    
    def _validate_pdf(self, file_path: Path) -> Dict[str, any]:
        """Validate PDF document."""
        result = {'errors': [], 'warnings': [], 'info': {}}
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = len(pdf_reader.pages)
                
                if num_pages == 0:
                    result['errors'].append("PDF contains no pages")
                elif num_pages > 10:
                    result['warnings'].append(f"PDF has {num_pages} pages, only first 10 will be processed")
                
                result['info'] = {
                    'num_pages': num_pages,
                    'is_encrypted': pdf_reader.is_encrypted
                }
                
                if pdf_reader.is_encrypted:
                    result['errors'].append("Encrypted PDFs are not supported")
                    
        except Exception as e:
            result['errors'].append(f"PDF validation error: {str(e)}")
        
        return result
    
    def _validate_image(self, file_path: Path) -> Dict[str, any]:
        """Validate image document."""
        result = {'errors': [], 'warnings': [], 'info': {}}
        
        try:
            with Image.open(file_path) as img:
                width, height = img.size
                
                if width < self.MIN_IMAGE_SIZE[0] or height < self.MIN_IMAGE_SIZE[1]:
                    result['errors'].append(
                        f"Image too small: {width}x{height}. Minimum: {self.MIN_IMAGE_SIZE}"
                    )
                
                if width > self.MAX_IMAGE_SIZE[0] or height > self.MAX_IMAGE_SIZE[1]:
                    result['warnings'].append(
                        f"Image very large: {width}x{height}. Consider resizing for faster processing"
                    )
                
                result['info'] = {
                    'width': width,
                    'height': height,
                    'format': img.format,
                    'mode': img.mode
                }
                
        except Exception as e:
            result['errors'].append(f"Image validation error: {str(e)}")
        
        return result
    
    def preprocess_document(self, file_path: str, document_type: str = "unknown") -> Dict[str, any]:
        """
        Preprocess document for AI analysis.
        
        Args:
            file_path: Path to the document file
            document_type: Type of document (passport, driver_license, national_id)
            
        Returns:
            Dictionary containing preprocessed data and metadata
        """
        file_path = Path(file_path)
        
        # Validate document first
        validation = self.validate_document(file_path)
        if not validation['is_valid']:
            return {
                'success': False,
                'error': 'Document validation failed',
                'validation_errors': validation['errors']
            }
        
        try:
            file_extension = file_path.suffix.lower()
            
            if file_extension == '.pdf':
                return self._preprocess_pdf(file_path, document_type)
            else:
                return self._preprocess_image(file_path, document_type)
                
        except Exception as e:
            logger.error(f"Error preprocessing document {file_path}: {str(e)}")
            return {
                'success': False,
                'error': f'Preprocessing error: {str(e)}'
            }
    
    def _preprocess_pdf(self, file_path: Path, document_type: str) -> Dict[str, any]:
        """Preprocess PDF document."""
        processed_images = []
        
        try:
            import fitz  # PyMuPDF
            
            pdf_document = fitz.open(file_path)
            
            for page_num in range(min(10, len(pdf_document))):  # Process max 10 pages
                page = pdf_document.load_page(page_num)
                
                # Convert to image
                mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better quality
                pix = page.get_pixmap(matrix=mat)
                img_data = pix.tobytes("png")
                
                # Convert to OpenCV format
                nparr = np.frombuffer(img_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                # Preprocess image
                processed_img = self._enhance_image(img, document_type)
                
                # Save processed image
                output_path = self.output_dir / f"{file_path.stem}_page_{page_num}.png"
                cv2.imwrite(str(output_path), processed_img)
                
                processed_images.append({
                    'page_number': page_num,
                    'image_path': str(output_path),
                    'dimensions': processed_img.shape[:2]
                })
            
            pdf_document.close()
            
            return {
                'success': True,
                'document_type': 'pdf',
                'processed_images': processed_images,
                'num_pages': len(processed_images)
            }
            
        except ImportError:
            logger.error("PyMuPDF not installed. Install with: pip install PyMuPDF")
            return {
                'success': False,
                'error': 'PDF processing requires PyMuPDF library'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'PDF preprocessing error: {str(e)}'
            }
    
    def _preprocess_image(self, file_path: Path, document_type: str) -> Dict[str, any]:
        """Preprocess image document."""
        try:
            # Load image
            img = cv2.imread(str(file_path))
            if img is None:
                return {
                    'success': False,
                    'error': 'Could not load image'
                }
            
            # Preprocess image
            processed_img = self._enhance_image(img, document_type)
            
            # Save processed image
            output_path = self.output_dir / f"{file_path.stem}_processed.png"
            cv2.imwrite(str(output_path), processed_img)
            
            return {
                'success': True,
                'document_type': 'image',
                'processed_images': [{
                    'page_number': 0,
                    'image_path': str(output_path),
                    'dimensions': processed_img.shape[:2]
                }],
                'num_pages': 1
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Image preprocessing error: {str(e)}'
            }
    
    def _enhance_image(self, img: np.ndarray, document_type: str) -> np.ndarray:
        """
        Enhance image quality for better OCR and AI analysis.
        
        Args:
            img: Input image as numpy array
            document_type: Type of document for specific enhancements
            
        Returns:
            Enhanced image
        """
        # Convert to grayscale for processing
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img.copy()
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(gray)
        
        # Enhance contrast using CLAHE
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(denoised)
        
        # Sharpen image
        kernel = np.array([[-1, -1, -1],
                          [-1,  9, -1],
                          [-1, -1, -1]])
        sharpened = cv2.filter2D(enhanced, -1, kernel)
        
        # Document-specific enhancements
        if document_type in ['passport', 'national_id']:
            # Additional enhancement for official documents
            sharpened = self._enhance_document_specific(sharpened, document_type)
        
        # Convert back to BGR for consistency
        if len(img.shape) == 3:
            result = cv2.cvtColor(sharpened, cv2.COLOR_GRAY2BGR)
        else:
            result = sharpened
        
        return result
    
    def _enhance_document_specific(self, img: np.ndarray, document_type: str) -> np.ndarray:
        """Apply document-specific enhancements."""
        if document_type == 'passport':
            # Passport-specific enhancements
            # Reduce noise in machine-readable zone
            img = cv2.bilateralFilter(img, 9, 75, 75)
        
        elif document_type == 'driver_license':
            # Driver's license specific enhancements
            # Enhance text areas
            img = cv2.adaptiveThreshold(img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                      cv2.THRESH_BINARY, 11, 2)
        
        return img
    
    def extract_document_regions(self, img_path: str) -> Dict[str, any]:
        """
        Extract specific regions from document (e.g., photo, text areas).
        
        Args:
            img_path: Path to processed image
            
        Returns:
            Dictionary containing extracted regions
        """
        try:
            img = cv2.imread(img_path)
            if img is None:
                return {'success': False, 'error': 'Could not load image'}
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Find contours
            edges = cv2.Canny(gray, 50, 150)
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            regions = []
            for i, contour in enumerate(contours):
                # Filter small contours
                if cv2.contourArea(contour) > 1000:
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # Extract region
                    region = img[y:y+h, x:x+w]
                    
                    # Save region
                    region_path = str(self.output_dir / f"region_{i}.png")
                    cv2.imwrite(region_path, region)
                    
                    regions.append({
                        'region_id': i,
                        'bbox': [x, y, w, h],
                        'area': cv2.contourArea(contour),
                        'path': region_path
                    })
            
            return {
                'success': True,
                'regions': regions,
                'num_regions': len(regions)
            }
            
        except Exception as e:
            logger.error(f"Error extracting regions from {img_path}: {str(e)}")
            return {
                'success': False,
                'error': f'Region extraction error: {str(e)}'
            }


# Example usage
if __name__ == "__main__":
    processor = DocumentProcessor()
    
    # Test document validation
    result = processor.validate_document("sample_passport.pdf")
    print("Validation result:", result)
    
    # Test document preprocessing
    if result['is_valid']:
        processed = processor.preprocess_document("sample_passport.pdf", "passport")
        print("Preprocessing result:", processed)