"""
Test suite for AI Verification module
"""

import pytest
import tempfile
import os
from pathlib import Path
import cv2
import numpy as np
from unittest.mock import patch, MagicMock

# Import modules to test
from src.ai_verification.document_processor import DocumentProcessor
from src.ai_verification.ocr_engine import OCREngine
from src.ai_verification.fraud_detector import FraudDetector


class TestDocumentProcessor:
    """Test cases for DocumentProcessor class."""
    
    @pytest.fixture
    def processor(self):
        """Create a DocumentProcessor instance for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield DocumentProcessor(output_dir=temp_dir)
    
    @pytest.fixture
    def sample_image(self):
        """Create a sample image for testing."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
            # Create a simple test image
            img = np.ones((200, 300, 3), dtype=np.uint8) * 255
            cv2.imwrite(temp_file.name, img)
            yield temp_file.name
        os.unlink(temp_file.name)
    
    def test_validate_document_valid_image(self, processor, sample_image):
        """Test validation of a valid image document."""
        result = processor.validate_document(sample_image)
        
        assert result['is_valid'] is True
        assert len(result['errors']) == 0
        assert 'file_info' in result
        assert result['file_info']['extension'] == '.png'
    
    def test_validate_document_nonexistent_file(self, processor):
        """Test validation of a non-existent file."""
        result = processor.validate_document("nonexistent_file.pdf")
        
        assert result['is_valid'] is False
        assert "File does not exist" in result['errors']
    
    def test_validate_document_unsupported_format(self, processor):
        """Test validation of unsupported file format."""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
            temp_file.write(b"test content")
            temp_file.flush()
            
            result = processor.validate_document(temp_file.name)
            
            assert result['is_valid'] is False
            assert any("Unsupported file format" in error for error in result['errors'])
        
        os.unlink(temp_file.name)
    
    def test_preprocess_image(self, processor, sample_image):
        """Test image preprocessing."""
        result = processor.preprocess_document(sample_image, "passport")
        
        assert result['success'] is True
        assert result['document_type'] == 'image'
        assert len(result['processed_images']) == 1
        assert 'image_path' in result['processed_images'][0]


class TestOCREngine:
    """Test cases for OCREngine class."""
    
    @pytest.fixture
    def ocr_engine(self):
        """Create an OCREngine instance for testing."""
        return OCREngine()
    
    @pytest.fixture
    def sample_text_image(self):
        """Create a sample image with text for testing."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
            # Create a simple image with text
            img = np.ones((100, 300, 3), dtype=np.uint8) * 255
            cv2.putText(img, 'SAMPLE TEXT', (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
            cv2.imwrite(temp_file.name, img)
            yield temp_file.name
        os.unlink(temp_file.name)
    
    @patch('pytesseract.image_to_data')
    def test_extract_text_mock(self, mock_tesseract, ocr_engine, sample_text_image):
        """Test text extraction with mocked Tesseract."""
        # Mock Tesseract response
        mock_tesseract.return_value = {
            'text': ['', 'SAMPLE', 'TEXT'],
            'conf': [0, 95, 90],
            'left': [0, 10, 80],
            'top': [0, 40, 40],
            'width': [0, 60, 40],
            'height': [0, 20, 20]
        }
        
        result = ocr_engine.extract_text(sample_text_image, "passport")
        
        assert result['success'] is True
        assert 'extracted_text' in result
        assert 'SAMPLE TEXT' in result['extracted_text']['text']
    
    def test_get_ocr_config(self, ocr_engine):
        """Test OCR configuration for different document types."""
        passport_config = ocr_engine._get_ocr_config("passport")
        license_config = ocr_engine._get_ocr_config("driver_license")
        default_config = ocr_engine._get_ocr_config("unknown")
        
        assert "--psm 6" in passport_config
        assert "--psm 6" in license_config
        assert "--psm 6" in default_config
    
    def test_extract_common_fields(self, ocr_engine):
        """Test extraction of common fields from text."""
        sample_text = "NAME: JOHN DOE\nDOB: 01/01/1990\nID: 123456789"
        
        result = ocr_engine._extract_common_fields(sample_text)
        
        assert 'name' in result or 'dates' in result or 'numbers' in result


class TestFraudDetector:
    """Test cases for FraudDetector class."""
    
    @pytest.fixture
    def fraud_detector(self):
        """Create a FraudDetector instance for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield FraudDetector(model_path=temp_dir)
    
    @pytest.fixture
    def sample_extracted_data(self):
        """Create sample extracted data for testing."""
        return {
            'extracted_text': {
                'text': 'PASSPORT\nJOHN DOE\n01/01/1990\n123456789',
                'avg_confidence': 85,
                'words': [
                    {'text': 'PASSPORT', 'confidence': 90},
                    {'text': 'JOHN', 'confidence': 85},
                    {'text': 'DOE', 'confidence': 85},
                    {'text': '01/01/1990', 'confidence': 80},
                    {'text': '123456789', 'confidence': 90}
                ]
            },
            'structured_data': {
                'name': 'JOHN DOE',
                'dates': ['01/01/1990'],
                'numbers': ['123456789']
            }
        }
    
    @pytest.fixture
    def sample_image_path(self):
        """Create a sample image file for testing."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
            img = np.ones((200, 300, 3), dtype=np.uint8) * 255
            cv2.imwrite(temp_file.name, img)
            yield temp_file.name
        os.unlink(temp_file.name)
    
    def test_detect_fraud_valid_document(self, fraud_detector, sample_image_path, sample_extracted_data):
        """Test fraud detection on a valid document."""
        result = fraud_detector.detect_fraud(
            sample_image_path, 
            sample_extracted_data, 
            "passport"
        )
        
        assert result['success'] is True
        assert 'is_fraudulent' in result
        assert 'confidence_score' in result
        assert 'fraud_indicators' in result
        assert 'risk_level' in result
    
    def test_analyze_image_quality(self, fraud_detector):
        """Test image quality analysis."""
        # Create a test image
        img = np.ones((200, 300, 3), dtype=np.uint8) * 255
        
        result = fraud_detector._analyze_image_quality(img)
        
        assert 'suspicious' in result
        assert 'indicators' in result
        assert 'score' in result
        assert 'details' in result
    
    def test_analyze_text_consistency(self, fraud_detector, sample_extracted_data):
        """Test text consistency analysis."""
        result = fraud_detector._analyze_text_consistency(sample_extracted_data)
        
        assert 'suspicious' in result
        assert 'indicators' in result
        assert 'score' in result
    
    def test_detect_suspicious_text_patterns(self, fraud_detector):
        """Test detection of suspicious text patterns."""
        # Test with suspicious text
        suspicious_text = "XXXXXXXXXXXXX 000000000 TEST SAMPLE"
        patterns = fraud_detector._detect_suspicious_text_patterns(suspicious_text)
        
        assert len(patterns) > 0
        
        # Test with normal text
        normal_text = "JOHN DOE 01/01/1990 PASSPORT"
        patterns = fraud_detector._detect_suspicious_text_patterns(normal_text)
        
        # Should have fewer or no suspicious patterns
        assert isinstance(patterns, list)
    
    def test_is_sequential(self, fraud_detector):
        """Test sequential number detection."""
        # Test with sequential numbers
        assert fraud_detector._is_sequential("123456") is True
        assert fraud_detector._is_sequential("987654321") is True
        
        # Test with non-sequential numbers
        assert fraud_detector._is_sequential("135792") is False
        assert fraud_detector._is_sequential("111111") is False
    
    def test_is_impossible_date(self, fraud_detector):
        """Test impossible date detection."""
        # Test with impossible dates
        assert fraud_detector._is_impossible_date("13/01/1990") is True  # Invalid month
        assert fraud_detector._is_impossible_date("01/32/1990") is True  # Invalid day
        assert fraud_detector._is_impossible_date("01/01/2050") is True  # Future date
        
        # Test with valid dates
        assert fraud_detector._is_impossible_date("01/01/1990") is False
        assert fraud_detector._is_impossible_date("12/25/2000") is False
    
    def test_calculate_fraud_score(self, fraud_detector):
        """Test fraud score calculation."""
        sample_analyses = {
            'image_quality': {'score': 0.2, 'suspicious': False},
            'text_consistency': {'score': 0.1, 'suspicious': False},
            'template_matching': {'score': 0.3, 'suspicious': True},
            'metadata_analysis': {'score': 0.0, 'suspicious': False},
            'pattern_recognition': {'score': 0.4, 'suspicious': True}
        }
        
        score = fraud_detector._calculate_fraud_score(sample_analyses)
        
        assert 0.0 <= score <= 1.0
    
    def test_determine_risk_level(self, fraud_detector):
        """Test risk level determination."""
        assert fraud_detector._determine_risk_level(0.1) == 'low'
        assert fraud_detector._determine_risk_level(0.4) == 'medium'
        assert fraud_detector._determine_risk_level(0.7) == 'high'
        assert fraud_detector._determine_risk_level(0.9) == 'critical'


# Integration tests
class TestIntegration:
    """Integration tests for the AI verification system."""
    
    @pytest.fixture
    def verification_system(self):
        """Create integrated verification system components."""
        with tempfile.TemporaryDirectory() as temp_dir:
            processor = DocumentProcessor(output_dir=temp_dir)
            ocr_engine = OCREngine()
            fraud_detector = FraudDetector(model_path=temp_dir)
            
            yield {
                'processor': processor,
                'ocr_engine': ocr_engine,
                'fraud_detector': fraud_detector
            }
    
    @pytest.fixture
    def sample_document(self):
        """Create a sample document for end-to-end testing."""
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as temp_file:
            # Create a more realistic document image
            img = np.ones((400, 600, 3), dtype=np.uint8) * 255
            
            # Add some text
            cv2.putText(img, 'PASSPORT', (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
            cv2.putText(img, 'JOHN DOE', (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
            cv2.putText(img, '01/01/1990', (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
            cv2.putText(img, '123456789', (50, 200), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
            
            # Add some noise and features
            cv2.rectangle(img, (20, 20), (580, 380), (0, 0, 0), 2)
            
            cv2.imwrite(temp_file.name, img)
            yield temp_file.name
        
        os.unlink(temp_file.name)
    
    def test_end_to_end_verification(self, verification_system, sample_document):
        """Test complete document verification workflow."""
        processor = verification_system['processor']
        ocr_engine = verification_system['ocr_engine']
        fraud_detector = verification_system['fraud_detector']
        
        # Step 1: Validate and preprocess document
        validation_result = processor.validate_document(sample_document)
        assert validation_result['is_valid'] is True
        
        preprocessing_result = processor.preprocess_document(sample_document, "passport")
        assert preprocessing_result['success'] is True
        
        # Step 2: Extract text with OCR (mocked)
        with patch('pytesseract.image_to_data') as mock_tesseract:
            mock_tesseract.return_value = {
                'text': ['', 'PASSPORT', 'JOHN', 'DOE', '01/01/1990', '123456789'],
                'conf': [0, 95, 90, 90, 85, 95],
                'left': [0, 50, 50, 100, 50, 50],
                'top': [0, 40, 90, 90, 140, 190],
                'width': [0, 100, 50, 50, 100, 100],
                'height': [0, 30, 30, 30, 30, 30]
            }
            
            ocr_result = ocr_engine.extract_text(
                preprocessing_result['processed_images'][0]['image_path'], 
                "passport"
            )
            assert ocr_result['success'] is True
        
        # Step 3: Detect fraud
        fraud_result = fraud_detector.detect_fraud(
            sample_document,
            ocr_result,
            "passport"
        )
        assert fraud_result['success'] is True
        
        # Verify complete workflow
        assert 'is_fraudulent' in fraud_result
        assert 'confidence_score' in fraud_result
        assert isinstance(fraud_result['fraud_indicators'], list)


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])