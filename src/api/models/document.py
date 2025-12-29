"""
Document model for KYC verification system.

This module defines the Document model for managing uploaded documents
and their verification status.
"""

import os
import hashlib
from datetime import datetime
from enum import Enum
from .database import db, BaseModel


class DocumentType(Enum):
    """Enumeration of supported document types."""
    PASSPORT = "passport"
    DRIVERS_LICENSE = "drivers_license"
    NATIONAL_ID = "national_id"
    UTILITY_BILL = "utility_bill"
    BANK_STATEMENT = "bank_statement"
    PROOF_OF_ADDRESS = "proof_of_address"
    SELFIE = "selfie"
    OTHER = "other"


class DocumentStatus(Enum):
    """Enumeration of document verification statuses."""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


class Document(BaseModel):
    """Document model for storing uploaded documents and metadata."""
    
    __tablename__ = 'documents'
    
    # Basic information
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False, index=True)
    document_type = db.Column(db.String(50), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    file_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    mime_type = db.Column(db.String(100), nullable=False)
    
    # Document content
    document_number = db.Column(db.String(100), nullable=True)
    issuing_authority = db.Column(db.String(200), nullable=True)
    issue_date = db.Column(db.Date, nullable=True)
    expiry_date = db.Column(db.Date, nullable=True)
    country_code = db.Column(db.String(3), nullable=True)
    
    # Processing status
    status = db.Column(db.String(20), default=DocumentStatus.UPLOADED.value, nullable=False)
    upload_ip_address = db.Column(db.String(45), nullable=True)
    processing_started_at = db.Column(db.DateTime, nullable=True)
    processing_completed_at = db.Column(db.DateTime, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    
    # Verification results
    verification_id = db.Column(db.String(36), db.ForeignKey('verifications.id'), nullable=True)
    is_verified = db.Column(db.Boolean, nullable=True)
    confidence_score = db.Column(db.Float, nullable=True)
    
    # Blockchain storage
    ipfs_hash = db.Column(db.String(100), nullable=True, index=True)
    blockchain_hash = db.Column(db.String(66), nullable=True, index=True)
    
    # Document metadata (renamed to avoid SQLAlchemy reserved word)
    doc_metadata = db.Column(db.JSON, nullable=True)
    extracted_data = db.Column(db.JSON, nullable=True)
    processing_logs = db.Column(db.JSON, nullable=True)
    
    # Security
    encryption_key = db.Column(db.String(255), nullable=True)
    is_encrypted = db.Column(db.Boolean, default=False, nullable=False)
    access_count = db.Column(db.Integer, default=0, nullable=False)
    last_accessed = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    # Link this Document to a specific Verification via verification_id
    verification = db.relationship(
        'Verification',
        primaryjoin='Document.verification_id == Verification.id',
        foreign_keys='Document.verification_id',
        uselist=False
    )
    
    def __init__(self, user_id, document_type, file_name, file_path, file_size, 
                 mime_type, **kwargs):
        """Initialize document with required fields."""
        super().__init__(**kwargs)
        self.user_id = user_id
        self.document_type = document_type
        self.file_name = file_name
        self.file_path = file_path
        self.file_size = file_size
        self.mime_type = mime_type
        self.file_hash = self._calculate_file_hash()
    
    def __repr__(self):
        return f'<Document {self.file_name} ({self.document_type})>'
    
    def _calculate_file_hash(self):
        """Calculate SHA-256 hash of the file."""
        try:
            hash_sha256 = hashlib.sha256()
            with open(self.file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception:
            return None
    
    def get_file_extension(self):
        """Get file extension."""
        return os.path.splitext(self.file_name)[1].lower()
    
    def is_image(self):
        """Check if document is an image file."""
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']
        return self.get_file_extension() in image_extensions
    
    def is_pdf(self):
        """Check if document is a PDF file."""
        return self.get_file_extension() == '.pdf'
    
    def update_status(self, status, error_message=None):
        """Update document status."""
        valid_statuses = [s.value for s in DocumentStatus]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")
        
        old_status = self.status
        self.status = status
        
        if status == DocumentStatus.PROCESSING.value and old_status != status:
            self.processing_started_at = datetime.utcnow()
        elif status in [DocumentStatus.COMPLETED.value, DocumentStatus.FAILED.value, 
                       DocumentStatus.REJECTED.value] and old_status != status:
            self.processing_completed_at = datetime.utcnow()
        
        if error_message:
            self.error_message = error_message
        
        self.save()
    
    def record_access(self):
        """Record document access."""
        self.access_count += 1
        self.last_accessed = datetime.utcnow()
        self.save()
    
    def get_processing_duration(self):
        """Get processing duration in seconds."""
        if self.processing_started_at and self.processing_completed_at:
            return (self.processing_completed_at - self.processing_started_at).total_seconds()
        return None
    
    def is_expired(self):
        """Check if document is expired based on expiry date."""
        if self.expiry_date is None:
            return False
        return datetime.utcnow().date() > self.expiry_date
    
    def days_until_expiry(self):
        """Get number of days until document expires."""
        if self.expiry_date is None:
            return None
        today = datetime.utcnow().date()
        if self.expiry_date <= today:
            return 0
        return (self.expiry_date - today).days
    
    def add_processing_log(self, step, status, message=None, data=None):
        """Add processing log entry."""
        if self.processing_logs is None:
            self.processing_logs = []
        
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'step': step,
            'status': status,
            'message': message,
            'data': data
        }
        
        self.processing_logs.append(log_entry)
        self.save()
    
    def get_verification_summary(self):
        """Get verification summary."""
        # Derive is_fraudulent from verification if available
        is_fraudulent = None
        if self.verification is not None:
            if self.verification.is_verified is None:
                is_fraudulent = None
            else:
                is_fraudulent = not bool(self.verification.is_verified)
        elif self.is_verified is not None:
            is_fraudulent = not bool(self.is_verified)

        return {
            'status': self.status,
            'is_verified': self.is_verified,
            'is_fraudulent': is_fraudulent,
            'confidence_score': self.confidence_score,
            'has_blockchain_record': bool(self.blockchain_hash),
            'has_ipfs_storage': bool(self.ipfs_hash),
            'processing_duration': self.get_processing_duration(),
            'is_expired': self.is_expired(),
            'days_until_expiry': self.days_until_expiry()
        }
    
    def to_dict(self, exclude_fields=None, include_sensitive=False):
        """Convert document to dictionary with security considerations."""
        default_exclude = ['file_path', 'encryption_key'] if not include_sensitive else []
        exclude_fields = (exclude_fields or []) + default_exclude
        
        doc_dict = super().to_dict(exclude_fields=exclude_fields)
        
        # Add computed fields
        doc_dict['file_extension'] = self.get_file_extension()
        doc_dict['is_image'] = self.is_image()
        doc_dict['is_pdf'] = self.is_pdf()
        doc_dict['verification_summary'] = self.get_verification_summary()
        # Also include a top-level convenience flag
        ver_sum = doc_dict['verification_summary']
        doc_dict['is_fraudulent'] = ver_sum.get('is_fraudulent')
        
        return doc_dict
    
    @classmethod
    def find_by_user(cls, user_id):
        """Find documents by user ID."""
        return cls.query.filter_by(user_id=user_id).all()
    
    @classmethod
    def find_by_hash(cls, file_hash):
        """Find document by file hash."""
        return cls.query.filter_by(file_hash=file_hash).first()
    
    @classmethod
    def find_by_status(cls, status):
        """Find documents by status."""
        return cls.query.filter_by(status=status).all()
    
    @classmethod
    def find_by_type(cls, document_type):
        """Find documents by type."""
        return cls.query.filter_by(document_type=document_type).all()
    
    @classmethod
    def find_expired_documents(cls):
        """Find all expired documents."""
        today = datetime.utcnow().date()
        return cls.query.filter(cls.expiry_date <= today).all()
    
    @classmethod
    def find_expiring_soon(cls, days=30):
        """Find documents expiring within specified days."""
        from datetime import timedelta
        future_date = datetime.utcnow().date() + timedelta(days=days)
        today = datetime.utcnow().date()
        return cls.query.filter(
            cls.expiry_date > today,
            cls.expiry_date <= future_date
        ).all()
    
    @classmethod
    def get_user_document_count(cls, user_id):
        """Get count of documents for a user."""
        return cls.query.filter_by(user_id=user_id).count()
    
    @classmethod
    def get_verification_stats(cls):
        """Get verification statistics."""
        total = cls.query.count()
        verified = cls.query.filter_by(is_verified=True).count()
        rejected = cls.query.filter_by(is_verified=False).count()
        pending = cls.query.filter_by(is_verified=None).count()
        
        return {
            'total': total,
            'verified': verified,
            'rejected': rejected,
            'pending': pending,
            'verification_rate': (verified / total * 100) if total > 0 else 0
        }
    
    @staticmethod
    def validate_document_type(document_type):
        """Validate document type."""
        valid_types = [t.value for t in DocumentType]
        return document_type in valid_types
    
    @staticmethod
    def get_supported_mime_types():
        """Get list of supported MIME types."""
        return [
            'image/jpeg',
            'image/png',
            'image/gif',
            'image/bmp',
            'image/tiff',
            'application/pdf'
        ]
    
    @staticmethod
    def is_supported_mime_type(mime_type):
        """Check if MIME type is supported."""
        return mime_type in Document.get_supported_mime_types()
    
    @staticmethod
    def get_max_file_size():
        """Get maximum allowed file size in bytes."""
        return 16 * 1024 * 1024  # 16MB