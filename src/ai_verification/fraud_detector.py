"""
Fraud Detection Module for KYC Verification

This module contains AI models and algorithms for detecting fraudulent documents
and suspicious patterns in KYC verification process.
"""

import cv2
import numpy as np
import tensorflow as tf
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib
from typing import Dict, List, Optional, Any, Tuple
import logging
import json
from pathlib import Path
import hashlib
from datetime import datetime

logger = logging.getLogger(__name__)


class FraudDetector:
    """
    AI-powered fraud detection system for KYC documents.
    """
    
    def __init__(self, model_path: str = "models/"):
        """
        Initialize fraud detection system.
        
        Args:
            model_path: Path to directory containing trained models
        """
        self.model_path = Path(model_path)
        self.model_path.mkdir(parents=True, exist_ok=True)
        
        # Load or initialize models
        self.document_classifier = None
        self.authenticity_model = None
        self.anomaly_detector = None
        self.scaler = StandardScaler()
        
        # Fraud indicators and thresholds
        self.fraud_indicators = {
            'image_quality': 0.3,
            'text_consistency': 0.4,
            'template_matching': 0.5,
            'metadata_analysis': 0.3,
            'pattern_recognition': 0.6
        }
        
        self.confidence_threshold = 0.7
        self._load_models()
    
    def _load_models(self):
        """Load pre-trained models from disk."""
        try:
            # Load document classifier
            classifier_path = self.model_path / "document_classifier.h5"
            if classifier_path.exists():
                self.document_classifier = tf.keras.models.load_model(str(classifier_path))
                logger.info("Document classifier loaded successfully")
            
            # Load authenticity model
            authenticity_path = self.model_path / "authenticity_model.h5"
            if authenticity_path.exists():
                self.authenticity_model = tf.keras.models.load_model(str(authenticity_path))
                logger.info("Authenticity model loaded successfully")
            
            # Load anomaly detector
            anomaly_path = self.model_path / "anomaly_detector.joblib"
            if anomaly_path.exists():
                self.anomaly_detector = joblib.load(str(anomaly_path))
                logger.info("Anomaly detector loaded successfully")
            
            # Load scaler
            scaler_path = self.model_path / "scaler.joblib"
            if scaler_path.exists():
                self.scaler = joblib.load(str(scaler_path))
                logger.info("Feature scaler loaded successfully")
                
        except Exception as e:
            logger.warning(f"Error loading models: {str(e)}. Using default models.")
            self._initialize_default_models()
    
    def _initialize_default_models(self):
        """Initialize default models when pre-trained models are not available."""
        try:
            # Initialize simple anomaly detector
            self.anomaly_detector = IsolationForest(
                contamination=0.1,
                random_state=42
            )
            
            logger.info("Default models initialized")
            
        except Exception as e:
            logger.error(f"Error initializing default models: {str(e)}")
    
    def detect_fraud(self, image_path: str, extracted_data: Dict[str, Any], 
                    document_type: str) -> Dict[str, Any]:
        """
        Comprehensive fraud detection analysis.
        
        Args:
            image_path: Path to document image
            extracted_data: OCR and processed data from document
            document_type: Type of document being analyzed
            
        Returns:
            Dictionary containing fraud analysis results
        """
        try:
            fraud_analysis = {
                'is_fraudulent': False,
                'confidence_score': 0.0,
                'fraud_indicators': [],
                'risk_level': 'low',
                'analysis_details': {}
            }
            
            # Load image
            img = cv2.imread(image_path)
            if img is None:
                return {
                    'success': False,
                    'error': 'Could not load image for fraud analysis'
                }
            
            # Run various fraud detection checks
            image_analysis = self._analyze_image_quality(img)
            text_analysis = self._analyze_text_consistency(extracted_data)
            template_analysis = self._analyze_template_matching(img, document_type)
            metadata_analysis = self._analyze_metadata(image_path, extracted_data)
            pattern_analysis = self._analyze_suspicious_patterns(extracted_data)
            
            # Combine all analyses
            all_analyses = {
                'image_quality': image_analysis,
                'text_consistency': text_analysis,
                'template_matching': template_analysis,
                'metadata_analysis': metadata_analysis,
                'pattern_recognition': pattern_analysis
            }
            
            # Calculate overall fraud score
            fraud_score = self._calculate_fraud_score(all_analyses)
            
            # Determine if document is fraudulent
            is_fraudulent = fraud_score > self.confidence_threshold
            
            # Collect fraud indicators
            fraud_indicators = []
            for analysis_type, analysis_result in all_analyses.items():
                if analysis_result.get('suspicious', False):
                    fraud_indicators.extend(analysis_result.get('indicators', []))
            
            # Determine risk level
            risk_level = self._determine_risk_level(fraud_score)
            
            fraud_analysis.update({
                'is_fraudulent': is_fraudulent,
                'confidence_score': fraud_score,
                'fraud_indicators': fraud_indicators,
                'risk_level': risk_level,
                'analysis_details': all_analyses,
                'success': True
            })
            
            return fraud_analysis
            
        except Exception as e:
            logger.error(f"Fraud detection error for {image_path}: {str(e)}")
            return {
                'success': False,
                'error': f'Fraud detection failed: {str(e)}'
            }
    
    def _analyze_image_quality(self, img: np.ndarray) -> Dict[str, Any]:
        """Analyze image quality indicators that might suggest fraud."""
        analysis = {
            'suspicious': False,
            'indicators': [],
            'score': 0.0,
            'details': {}
        }
        
        try:
            # Convert to grayscale for analysis
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
            
            # Check image sharpness (Laplacian variance)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            analysis['details']['sharpness'] = float(laplacian_var)
            
            if laplacian_var < 100:  # Threshold for blurry images
                analysis['suspicious'] = True
                analysis['indicators'].append('Image appears blurry or low quality')
                analysis['score'] += 0.3
            
            # Check for JPEG compression artifacts
            compression_artifacts = self._detect_compression_artifacts(gray)
            analysis['details']['compression_artifacts'] = compression_artifacts
            
            if compression_artifacts > 0.5:
                analysis['suspicious'] = True
                analysis['indicators'].append('High compression artifacts detected')
                analysis['score'] += 0.2
            
            # Check for unusual noise patterns
            noise_level = self._calculate_noise_level(gray)
            analysis['details']['noise_level'] = noise_level
            
            if noise_level > 0.7:
                analysis['suspicious'] = True
                analysis['indicators'].append('Unusual noise patterns detected')
                analysis['score'] += 0.2
            
            # Check image dimensions and aspect ratio
            height, width = gray.shape
            aspect_ratio = width / height
            analysis['details']['dimensions'] = [width, height]
            analysis['details']['aspect_ratio'] = aspect_ratio
            
            # Unusual aspect ratios might indicate manipulation
            if aspect_ratio < 0.5 or aspect_ratio > 3.0:
                analysis['suspicious'] = True
                analysis['indicators'].append('Unusual aspect ratio detected')
                analysis['score'] += 0.1
            
        except Exception as e:
            logger.error(f"Image quality analysis error: {str(e)}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _detect_compression_artifacts(self, img: np.ndarray) -> float:
        """Detect JPEG compression artifacts."""
        try:
            # Apply DCT to detect blocking artifacts
            blocks = []
            for i in range(0, img.shape[0] - 8, 8):
                for j in range(0, img.shape[1] - 8, 8):
                    block = img[i:i+8, j:j+8].astype(np.float32)
                    dct_block = cv2.dct(block)
                    blocks.append(dct_block)
            
            if not blocks:
                return 0.0
            
            # Analyze DCT coefficients for compression patterns
            avg_high_freq = np.mean([np.sum(np.abs(block[4:, 4:])) for block in blocks])
            return min(avg_high_freq / 1000.0, 1.0)  # Normalize to 0-1
            
        except Exception:
            return 0.0
    
    def _calculate_noise_level(self, img: np.ndarray) -> float:
        """Calculate noise level in image."""
        try:
            # Use high-pass filter to detect noise
            kernel = np.array([[-1, -1, -1],
                              [-1,  8, -1],
                              [-1, -1, -1]])
            
            filtered = cv2.filter2D(img, -1, kernel)
            noise_level = np.std(filtered) / 255.0
            return min(noise_level, 1.0)
            
        except Exception:
            return 0.0
    
    def _analyze_text_consistency(self, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze text consistency and OCR confidence."""
        analysis = {
            'suspicious': False,
            'indicators': [],
            'score': 0.0,
            'details': {}
        }
        
        try:
            if 'extracted_text' not in extracted_data:
                return analysis
            
            text_data = extracted_data['extracted_text']
            
            # Check OCR confidence
            avg_confidence = text_data.get('avg_confidence', 0)
            analysis['details']['ocr_confidence'] = avg_confidence
            
            if avg_confidence < 60:  # Low OCR confidence
                analysis['suspicious'] = True
                analysis['indicators'].append('Low OCR confidence detected')
                analysis['score'] += 0.4
            
            # Check for inconsistent fonts/styles (simplified)
            words = text_data.get('words', [])
            if words:
                confidence_variance = np.var([word['confidence'] for word in words])
                analysis['details']['confidence_variance'] = confidence_variance
                
                if confidence_variance > 500:  # High variance in confidence
                    analysis['suspicious'] = True
                    analysis['indicators'].append('Inconsistent text quality detected')
                    analysis['score'] += 0.3
            
            # Check for suspicious character patterns
            full_text = text_data.get('text', '')
            suspicious_patterns = self._detect_suspicious_text_patterns(full_text)
            analysis['details']['suspicious_patterns'] = suspicious_patterns
            
            if suspicious_patterns:
                analysis['suspicious'] = True
                analysis['indicators'].extend(suspicious_patterns)
                analysis['score'] += 0.2 * len(suspicious_patterns)
            
        except Exception as e:
            logger.error(f"Text consistency analysis error: {str(e)}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _detect_suspicious_text_patterns(self, text: str) -> List[str]:
        """Detect suspicious patterns in extracted text."""
        patterns = []
        
        # Check for repeated characters (might indicate OCR errors or manipulation)
        if len(set(text)) < len(text) * 0.3:  # Too many repeated characters
            patterns.append('Excessive character repetition detected')
        
        # Check for unusual character combinations
        unusual_combos = ['XXX', '000', '111', '222', '333', '999']
        for combo in unusual_combos:
            if combo in text:
                patterns.append(f'Suspicious character sequence: {combo}')
        
        # Check for mixed languages/scripts (simplified)
        if any(ord(char) > 127 for char in text) and any(ord(char) < 127 for char in text):
            patterns.append('Mixed character encodings detected')
        
        return patterns
    
    def _analyze_template_matching(self, img: np.ndarray, document_type: str) -> Dict[str, Any]:
        """Analyze document template matching for authenticity."""
        analysis = {
            'suspicious': False,
            'indicators': [],
            'score': 0.0,
            'details': {}
        }
        
        try:
            # This is a simplified template matching analysis
            # In a real implementation, you would have reference templates for each document type
            
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
            
            # Check for expected document features
            features = self._extract_document_features(gray, document_type)
            analysis['details']['features'] = features
            
            # Validate features against expected patterns
            expected_features = self._get_expected_features(document_type)
            missing_features = []
            
            for feature_name, expected in expected_features.items():
                if feature_name not in features or features[feature_name] < expected['threshold']:
                    missing_features.append(feature_name)
            
            if missing_features:
                analysis['suspicious'] = True
                analysis['indicators'].append(f'Missing expected features: {missing_features}')
                analysis['score'] += 0.3 * len(missing_features) / len(expected_features)
            
        except Exception as e:
            logger.error(f"Template matching analysis error: {str(e)}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _extract_document_features(self, img: np.ndarray, document_type: str) -> Dict[str, float]:
        """Extract features specific to document type."""
        features = {}
        
        try:
            # Basic feature extraction
            height, width = img.shape
            
            # Edge density
            edges = cv2.Canny(img, 50, 150)
            edge_density = np.sum(edges > 0) / (height * width)
            features['edge_density'] = edge_density
            
            # Corner detection
            corners = cv2.goodFeaturesToTrack(img, maxCorners=100, qualityLevel=0.01, minDistance=10)
            features['corner_count'] = len(corners) if corners is not None else 0
            
            # Text region density (approximation)
            text_regions = self._estimate_text_regions(img)
            features['text_density'] = text_regions
            
            # Color distribution (if color image available)
            features['mean_intensity'] = np.mean(img)
            features['std_intensity'] = np.std(img)
            
        except Exception as e:
            logger.error(f"Feature extraction error: {str(e)}")
        
        return features
    
    def _estimate_text_regions(self, img: np.ndarray) -> float:
        """Estimate density of text regions in image."""
        try:
            # Apply morphological operations to find text regions
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            processed = cv2.morphologyEx(img, cv2.MORPH_CLOSE, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(processed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Filter contours that might be text
            text_area = 0
            total_area = img.shape[0] * img.shape[1]
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if 100 < area < total_area * 0.1:  # Reasonable text region size
                    text_area += area
            
            return text_area / total_area
            
        except Exception:
            return 0.0
    
    def _get_expected_features(self, document_type: str) -> Dict[str, Dict[str, float]]:
        """Get expected features for document type."""
        # This would be populated from training data in a real implementation
        expected_features = {
            'passport': {
                'edge_density': {'threshold': 0.1},
                'corner_count': {'threshold': 20},
                'text_density': {'threshold': 0.3}
            },
            'driver_license': {
                'edge_density': {'threshold': 0.08},
                'corner_count': {'threshold': 15},
                'text_density': {'threshold': 0.25}
            },
            'national_id': {
                'edge_density': {'threshold': 0.09},
                'corner_count': {'threshold': 18},
                'text_density': {'threshold': 0.28}
            }
        }
        
        return expected_features.get(document_type, {})
    
    def _analyze_metadata(self, image_path: str, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze metadata for suspicious patterns."""
        analysis = {
            'suspicious': False,
            'indicators': [],
            'score': 0.0,
            'details': {}
        }
        
        try:
            # Check file creation/modification times
            file_path = Path(image_path)
            stat = file_path.stat()
            
            creation_time = datetime.fromtimestamp(stat.st_ctime)
            modification_time = datetime.fromtimestamp(stat.st_mtime)
            
            analysis['details']['creation_time'] = creation_time.isoformat()
            analysis['details']['modification_time'] = modification_time.isoformat()
            
            # Check if file was recently modified (might indicate manipulation)
            time_diff = (datetime.now() - modification_time).total_seconds()
            if time_diff < 300:  # Modified within last 5 minutes
                analysis['suspicious'] = True
                analysis['indicators'].append('File recently modified')
                analysis['score'] += 0.2
            
            # Check file hash consistency
            file_hash = self._calculate_file_hash(image_path)
            analysis['details']['file_hash'] = file_hash
            
            # Additional metadata checks would go here
            # (EXIF data analysis, etc.)
            
        except Exception as e:
            logger.error(f"Metadata analysis error: {str(e)}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of file."""
        try:
            hash_sha256 = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception:
            return ""
    
    def _analyze_suspicious_patterns(self, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze for known suspicious patterns in data."""
        analysis = {
            'suspicious': False,
            'indicators': [],
            'score': 0.0,
            'details': {}
        }
        
        try:
            if 'structured_data' not in extracted_data:
                return analysis
            
            structured_data = extracted_data['structured_data']
            
            # Check for common fraud patterns
            fraud_patterns = self._check_fraud_patterns(structured_data)
            analysis['details']['fraud_patterns'] = fraud_patterns
            
            if fraud_patterns:
                analysis['suspicious'] = True
                analysis['indicators'].extend(fraud_patterns)
                analysis['score'] += 0.5
            
            # Check data consistency
            consistency_issues = self._check_data_consistency(structured_data)
            analysis['details']['consistency_issues'] = consistency_issues
            
            if consistency_issues:
                analysis['suspicious'] = True
                analysis['indicators'].extend(consistency_issues)
                analysis['score'] += 0.3
            
        except Exception as e:
            logger.error(f"Pattern analysis error: {str(e)}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _check_fraud_patterns(self, data: Dict[str, Any]) -> List[str]:
        """Check for known fraud patterns in extracted data."""
        patterns = []
        
        # Check for obviously fake data
        if 'name' in data:
            name = str(data['name']).upper()
            fake_names = ['TEST', 'SAMPLE', 'EXAMPLE', 'DUMMY', 'FAKE']
            if any(fake_name in name for fake_name in fake_names):
                patterns.append('Potentially fake name detected')
        
        # Check for sequential numbers (might indicate generated data)
        if 'numbers' in data:
            for number in data['numbers']:
                if self._is_sequential(str(number)):
                    patterns.append(f'Sequential number pattern: {number}')
        
        # Check for impossible dates
        if 'dates' in data:
            for date_str in data['dates']:
                if self._is_impossible_date(date_str):
                    patterns.append(f'Impossible date detected: {date_str}')
        
        return patterns
    
    def _is_sequential(self, number_str: str) -> bool:
        """Check if number contains sequential digits."""
        if len(number_str) < 3:
            return False
        
        consecutive_count = 0
        for i in range(len(number_str) - 1):
            if number_str[i].isdigit() and number_str[i+1].isdigit():
                if int(number_str[i+1]) == int(number_str[i]) + 1:
                    consecutive_count += 1
                    if consecutive_count >= 3:  # 4 consecutive digits
                        return True
                else:
                    consecutive_count = 0
        
        return False
    
    def _is_impossible_date(self, date_str: str) -> bool:
        """Check if date is impossible (future birth date, etc.)."""
        try:
            # This is a simplified check
            # Parse date and check for obvious impossibilities
            parts = date_str.replace('-', '/').split('/')
            if len(parts) == 3:
                month, day, year = map(int, parts)
                
                # Check for impossible month/day
                if month > 12 or month < 1:
                    return True
                if day > 31 or day < 1:
                    return True
                
                # Check for future birth dates
                current_year = datetime.now().year
                if year > current_year:
                    return True
                
                # Check for unreasonably old dates
                if year < 1900:
                    return True
            
        except (ValueError, IndexError):
            return True  # If we can't parse it, it might be invalid
        
        return False
    
    def _check_data_consistency(self, data: Dict[str, Any]) -> List[str]:
        """Check for data consistency issues."""
        issues = []
        
        # Check if extracted data makes sense together
        # This is a simplified implementation
        
        if 'dates' in data and len(data['dates']) > 1:
            # Check date relationships (e.g., birth date vs expiry date)
            dates = data['dates']
            # Add specific consistency checks based on document type
        
        return issues
    
    def _calculate_fraud_score(self, analyses: Dict[str, Dict[str, Any]]) -> float:
        """Calculate overall fraud score from all analyses."""
        total_score = 0.0
        total_weight = 0.0
        
        for analysis_type, analysis_result in analyses.items():
            if analysis_type in self.fraud_indicators:
                weight = self.fraud_indicators[analysis_type]
                score = analysis_result.get('score', 0.0)
                
                total_score += score * weight
                total_weight += weight
        
        if total_weight > 0:
            return min(total_score / total_weight, 1.0)
        else:
            return 0.0
    
    def _determine_risk_level(self, fraud_score: float) -> str:
        """Determine risk level based on fraud score."""
        if fraud_score < 0.3:
            return 'low'
        elif fraud_score < 0.6:
            return 'medium'
        elif fraud_score < 0.8:
            return 'high'
        else:
            return 'critical'
    
    def train_models(self, training_data: List[Dict[str, Any]]):
        """Train fraud detection models with new data."""
        try:
            # Extract features for training
            features = []
            labels = []
            
            for sample in training_data:
                feature_vector = self._extract_training_features(sample)
                features.append(feature_vector)
                labels.append(sample['is_fraudulent'])
            
            if features:
                # Train anomaly detector
                X = np.array(features)
                X_scaled = self.scaler.fit_transform(X)
                
                self.anomaly_detector.fit(X_scaled)
                
                # Save updated models
                self._save_models()
                
                logger.info(f"Models trained with {len(features)} samples")
                
        except Exception as e:
            logger.error(f"Model training error: {str(e)}")
    
    def _extract_training_features(self, sample: Dict[str, Any]) -> List[float]:
        """Extract features for model training."""
        # This would extract numerical features from the sample
        # For now, return a dummy feature vector
        return [0.0] * 10
    
    def _save_models(self):
        """Save trained models to disk."""
        try:
            if self.anomaly_detector:
                joblib.dump(self.anomaly_detector, 
                           str(self.model_path / "anomaly_detector.joblib"))
            
            if hasattr(self.scaler, 'scale_'):
                joblib.dump(self.scaler, 
                           str(self.model_path / "scaler.joblib"))
            
            logger.info("Models saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving models: {str(e)}")


# Example usage
if __name__ == "__main__":
    detector = FraudDetector()
    
    # Example fraud detection
    sample_data = {
        'extracted_text': {
            'text': 'Sample passport text',
            'avg_confidence': 85,
            'words': []
        },
        'structured_data': {
            'name': 'John Doe',
            'dates': ['01/01/1990'],
            'numbers': ['123456789']
        }
    }
    
    result = detector.detect_fraud("sample_passport.png", sample_data, "passport")
    print("Fraud Detection Result:", json.dumps(result, indent=2, default=str))