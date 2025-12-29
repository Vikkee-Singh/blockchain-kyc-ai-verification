"""
Verification model for KYC verification system.

This module defines the Verification model for storing verification results
and related metadata.
"""

from datetime import datetime
from enum import Enum
from .database import db, BaseModel


class VerificationStatus(Enum):
    """Enumeration of verification statuses."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class VerificationResult(Enum):
    """Enumeration of verification results."""
    PASSED = "passed"
    FAILED = "failed"
    INCONCLUSIVE = "inconclusive"


class Verification(BaseModel):
    """Verification model for storing verification results."""
    
    __tablename__ = 'verifications'
    
    # Basic information
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False, index=True)
    document_id = db.Column(db.String(36), db.ForeignKey('documents.id'), nullable=True, index=True)
    verification_type = db.Column(db.String(50), nullable=False)  # document, facial, identity, etc.
    
    # Verification status
    status = db.Column(db.String(20), default=VerificationStatus.PENDING.value, nullable=False)
    result = db.Column(db.String(20), nullable=True)  # passed, failed, inconclusive
    
    # Verification details
    is_verified = db.Column(db.Boolean, nullable=True)
    confidence_score = db.Column(db.Float, nullable=True)  # 0.0 to 1.0
    risk_score = db.Column(db.Float, nullable=True)  # 0.0 to 1.0
    
    # Processing information
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    processing_time = db.Column(db.Float, nullable=True)  # seconds
    
    # AI/ML Results
    fraud_indicators = db.Column(db.JSON, nullable=True)
    extracted_data = db.Column(db.JSON, nullable=True)
    verification_details = db.Column(db.JSON, nullable=True)
    anomalies_detected = db.Column(db.JSON, nullable=True)
    
    # Blockchain information
    blockchain_hash = db.Column(db.String(66), nullable=True, index=True)
    ipfs_hash = db.Column(db.String(100), nullable=True, index=True)
    smart_contract_address = db.Column(db.String(42), nullable=True)
    block_number = db.Column(db.Integer, nullable=True)
    
    # Review information
    reviewed_by = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=True)
    review_notes = db.Column(db.Text, nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    
    # Quality metrics
    image_quality_score = db.Column(db.Float, nullable=True)
    ocr_confidence = db.Column(db.Float, nullable=True)
    face_match_score = db.Column(db.Float, nullable=True)
    document_authenticity_score = db.Column(db.Float, nullable=True)
    
    # External verification
    external_verification_id = db.Column(db.String(100), nullable=True)
    external_provider = db.Column(db.String(50), nullable=True)
    external_response = db.Column(db.JSON, nullable=True)
    
    # Compliance
    sanctions_check = db.Column(db.Boolean, nullable=True)
    pep_check = db.Column(db.Boolean, nullable=True)  # Politically Exposed Person
    watchlist_check = db.Column(db.Boolean, nullable=True)
    
    # Metadata
    verification_metadata = db.Column(db.JSON, nullable=True)
    error_details = db.Column(db.JSON, nullable=True)
    
    # Relationships
    reviewer = db.relationship('User', foreign_keys=[reviewed_by], backref='reviewed_verifications')
    # Link to the source document via document_id
    document = db.relationship(
        'Document',
        primaryjoin='Verification.document_id == Document.id',
        foreign_keys='Verification.document_id',
    )
    
    def __init__(self, user_id, verification_type, **kwargs):
        """Initialize verification with required fields."""
        super().__init__(**kwargs)
        self.user_id = user_id
        self.verification_type = verification_type
        self.started_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<Verification {self.verification_type} for user {self.user_id}>'
    
    def start_verification(self):
        """Start verification process."""
        self.status = VerificationStatus.IN_PROGRESS.value
        self.started_at = datetime.utcnow()
        self.save()
    
    def complete_verification(self, is_verified, confidence_score=None, details=None):
        """Complete verification with results."""
        self.status = VerificationStatus.COMPLETED.value
        self.completed_at = datetime.utcnow()
        self.is_verified = is_verified
        
        if confidence_score is not None:
            self.confidence_score = confidence_score
        
        if details:
            self.verification_details = details
        
        # Calculate processing time
        if self.started_at:
            self.processing_time = (self.completed_at - self.started_at).total_seconds()
        
        # Set result based on verification outcome
        if is_verified:
            self.result = VerificationResult.PASSED.value
        elif is_verified is False:
            self.result = VerificationResult.FAILED.value
        else:
            self.result = VerificationResult.INCONCLUSIVE.value
        
        self.save()
    
    def fail_verification(self, error_details=None):
        """Mark verification as failed."""
        self.status = VerificationStatus.FAILED.value
        self.completed_at = datetime.utcnow()
        self.is_verified = False
        self.result = VerificationResult.FAILED.value
        
        if error_details:
            self.error_details = error_details
        
        if self.started_at:
            self.processing_time = (self.completed_at - self.started_at).total_seconds()
        
        self.save()
    
    def add_fraud_indicator(self, indicator_type, description, severity='medium', confidence=None):
        """Add fraud indicator."""
        if self.fraud_indicators is None:
            self.fraud_indicators = []
        
        indicator = {
            'type': indicator_type,
            'description': description,
            'severity': severity,
            'confidence': confidence,
            'detected_at': datetime.utcnow().isoformat()
        }
        
        self.fraud_indicators.append(indicator)
        self.save()
    
    def add_anomaly(self, anomaly_type, description, location=None, confidence=None):
        """Add detected anomaly."""
        if self.anomalies_detected is None:
            self.anomalies_detected = []
        
        anomaly = {
            'type': anomaly_type,
            'description': description,
            'location': location,
            'confidence': confidence,
            'detected_at': datetime.utcnow().isoformat()
        }
        
        self.anomalies_detected.append(anomaly)
        self.save()
    
    def set_blockchain_info(self, blockchain_hash, ipfs_hash=None, contract_address=None, block_number=None):
        """Set blockchain storage information."""
        self.blockchain_hash = blockchain_hash
        self.ipfs_hash = ipfs_hash
        self.smart_contract_address = contract_address
        self.block_number = block_number
        self.save()
    
    def add_review(self, reviewer_id, notes, approved=None):
        """Add manual review."""
        self.reviewed_by = reviewer_id
        self.review_notes = notes
        self.reviewed_at = datetime.utcnow()
        
        if approved is not None:
            self.is_verified = approved
            if approved:
                self.result = VerificationResult.PASSED.value
            else:
                self.result = VerificationResult.FAILED.value
        
        self.save()
    
    def get_fraud_risk_level(self):
        """Get fraud risk level based on indicators and scores."""
        if not self.fraud_indicators:
            return 'low'
        
        high_severity_count = sum(1 for indicator in self.fraud_indicators 
                                 if indicator.get('severity') == 'high')
        medium_severity_count = sum(1 for indicator in self.fraud_indicators 
                                   if indicator.get('severity') == 'medium')
        
        if high_severity_count > 0:
            return 'high'
        elif medium_severity_count > 2:
            return 'high'
        elif medium_severity_count > 0:
            return 'medium'
        else:
            return 'low'
    
    def get_verification_summary(self):
        """Get verification summary."""
        return {
            'status': self.status,
            'result': self.result,
            'is_verified': self.is_verified,
            'confidence_score': self.confidence_score,
            'risk_score': self.risk_score,
            'fraud_risk_level': self.get_fraud_risk_level(),
            'processing_time': self.processing_time,
            'has_blockchain_record': bool(self.blockchain_hash),
            'has_review': bool(self.reviewed_by),
            'fraud_indicators_count': len(self.fraud_indicators) if self.fraud_indicators else 0,
            'anomalies_count': len(self.anomalies_detected) if self.anomalies_detected else 0
        }
    
    def get_quality_metrics(self):
        """Get quality metrics summary."""
        return {
            'image_quality_score': self.image_quality_score,
            'ocr_confidence': self.ocr_confidence,
            'face_match_score': self.face_match_score,
            'document_authenticity_score': self.document_authenticity_score,
            'overall_quality': self._calculate_overall_quality()
        }
    
    def _calculate_overall_quality(self):
        """Calculate overall quality score."""
        scores = [
            self.image_quality_score,
            self.ocr_confidence,
            self.face_match_score,
            self.document_authenticity_score
        ]
        
        valid_scores = [score for score in scores if score is not None]
        if not valid_scores:
            return None
        
        return sum(valid_scores) / len(valid_scores)
    
    def to_dict(self, exclude_fields=None, include_sensitive=False):
        """Convert verification to dictionary."""
        verification_dict = super().to_dict(exclude_fields=exclude_fields)
        
        # Add computed fields
        verification_dict['verification_summary'] = self.get_verification_summary()
        verification_dict['quality_metrics'] = self.get_quality_metrics()
        
        return verification_dict
    
    @classmethod
    def find_by_user(cls, user_id):
        """Find verifications by user ID."""
        return cls.query.filter_by(user_id=user_id).all()
    
    @classmethod
    def find_by_document(cls, document_id):
        """Find verifications by document ID."""
        return cls.query.filter_by(document_id=document_id).all()
    
    @classmethod
    def find_by_status(cls, status):
        """Find verifications by status."""
        return cls.query.filter_by(status=status).all()
    
    @classmethod
    def find_pending_review(cls):
        """Find verifications pending manual review."""
        return cls.query.filter(
            cls.status == VerificationStatus.COMPLETED.value,
            cls.reviewed_by.is_(None),
            cls.confidence_score < 0.8  # Low confidence requires review
        ).all()
    
    @classmethod
    def find_failed_verifications(cls):
        """Find all failed verifications."""
        return cls.query.filter_by(result=VerificationResult.FAILED.value).all()
    
    @classmethod
    def get_verification_stats(cls):
        """Get verification statistics."""
        total = cls.query.count()
        passed = cls.query.filter_by(result=VerificationResult.PASSED.value).count()
        failed = cls.query.filter_by(result=VerificationResult.FAILED.value).count()
        inconclusive = cls.query.filter_by(result=VerificationResult.INCONCLUSIVE.value).count()
        pending = cls.query.filter_by(status=VerificationStatus.PENDING.value).count()
        
        return {
            'total': total,
            'passed': passed,
            'failed': failed,
            'inconclusive': inconclusive,
            'pending': pending,
            'pass_rate': (passed / total * 100) if total > 0 else 0
        }
    
    @classmethod
    def get_average_processing_time(cls):
        """Get average processing time."""
        verifications = cls.query.filter(cls.processing_time.isnot(None)).all()
        if not verifications:
            return None
        
        total_time = sum(v.processing_time for v in verifications)
        return total_time / len(verifications)
    
    @staticmethod
    def validate_verification_type(verification_type):
        """Validate verification type."""
        valid_types = ['document', 'identity', 'facial', 'address', 'phone', 'email']
        return verification_type in valid_types