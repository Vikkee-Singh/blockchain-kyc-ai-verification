"""
User model for KYC Verification system.

This module defines the User model for managing user accounts,
authentication, and profile information.
"""

from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from .database import db, BaseModel


class User(BaseModel):
    """User model for authentication and profile management."""
    
    __tablename__ = 'users'
    
    # Basic information
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone_number = db.Column(db.String(20), nullable=True)
    date_of_birth = db.Column(db.Date, nullable=True)
    
    # Profile information
    profile_picture = db.Column(db.String(255), nullable=True)
    address_line1 = db.Column(db.String(255), nullable=True)
    address_line2 = db.Column(db.String(255), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    postal_code = db.Column(db.String(20), nullable=True)
    country = db.Column(db.String(100), nullable=True)
    
    # Account status
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_verified = db.Column(db.Boolean, default=False, nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    email_verified = db.Column(db.Boolean, default=False, nullable=False)
    phone_verified = db.Column(db.Boolean, default=False, nullable=False)
    
    # KYC status
    kyc_status = db.Column(db.String(20), default='pending', nullable=False)  # pending, in_progress, approved, rejected
    kyc_level = db.Column(db.Integer, default=0, nullable=False)  # 0, 1, 2, 3
    risk_score = db.Column(db.Float, default=0.0, nullable=False)
    
    # Blockchain
    wallet_address = db.Column(db.String(42), unique=True, nullable=True, index=True)
    private_key_encrypted = db.Column(db.Text, nullable=True)
    
    # Authentication
    last_login = db.Column(db.DateTime, nullable=True)
    login_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime, nullable=True)
    password_reset_token = db.Column(db.String(255), nullable=True)
    password_reset_expires = db.Column(db.DateTime, nullable=True)
    email_verification_token = db.Column(db.String(255), nullable=True)
    
    # Relationships
    documents = db.relationship('Document', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    verifications = db.relationship('Verification', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    api_keys = db.relationship('APIKey', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, email, password, first_name, last_name, **kwargs):
        """Initialize user with required fields."""
        super().__init__(**kwargs)
        self.email = email.lower().strip()
        self.first_name = first_name.strip()
        self.last_name = last_name.strip()
        self.set_password(password)
    
    def __repr__(self):
        return f'<User {self.email}>'
    
    def set_password(self, password):
        """Set password hash."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if password is correct."""
        return check_password_hash(self.password_hash, password)
    
    def get_full_name(self):
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}"
    
    def get_initials(self):
        """Get user's initials."""
        return f"{self.first_name[0]}{self.last_name[0]}".upper()
    
    def is_account_locked(self):
        """Check if account is locked."""
        if self.locked_until is None:
            return False
        return datetime.utcnow() < self.locked_until
    
    def lock_account(self, duration_minutes=30):
        """Lock account for specified duration."""
        self.locked_until = datetime.utcnow() + timedelta(minutes=duration_minutes)
        self.save()
    
    def unlock_account(self):
        """Unlock account."""
        self.locked_until = None
        self.login_attempts = 0
        self.save()
    
    def increment_login_attempts(self):
        """Increment failed login attempts."""
        self.login_attempts += 1
        if self.login_attempts >= 5:
            self.lock_account()
        self.save()
    
    def reset_login_attempts(self):
        """Reset login attempts counter."""
        self.login_attempts = 0
        self.save()
    
    def record_login(self):
        """Record successful login."""
        self.last_login = datetime.utcnow()
        self.reset_login_attempts()
        self.save()
    
    def update_kyc_status(self, status, level=None, risk_score=None):
        """Update KYC status and related fields."""
        valid_statuses = ['pending', 'in_progress', 'approved', 'rejected']
        if status not in valid_statuses:
            raise ValueError(f"Invalid KYC status. Must be one of: {valid_statuses}")
        
        self.kyc_status = status
        if level is not None:
            self.kyc_level = level
        if risk_score is not None:
            self.risk_score = risk_score
        
        if status == 'approved':
            self.is_verified = True
        elif status == 'rejected':
            self.is_verified = False
        
        self.save()
    
    def get_verification_summary(self):
        """Get summary of user's verification status."""
        return {
            'kyc_status': self.kyc_status,
            'kyc_level': self.kyc_level,
            'is_verified': self.is_verified,
            'email_verified': self.email_verified,
            'phone_verified': self.phone_verified,
            'risk_score': self.risk_score,
            'documents_count': self.documents.count(),
            'verifications_count': self.verifications.count()
        }
    
    def to_dict(self, exclude_fields=None, include_sensitive=False):
        """Convert user to dictionary with security considerations."""
        default_exclude = ['password_hash', 'private_key_encrypted', 'password_reset_token', 
                          'email_verification_token']
        
        if not include_sensitive:
            exclude_fields = (exclude_fields or []) + default_exclude
        
        user_dict = super().to_dict(exclude_fields=exclude_fields)
        
        # Add computed fields
        user_dict['full_name'] = self.get_full_name()
        user_dict['initials'] = self.get_initials()
        user_dict['is_locked'] = self.is_account_locked()
        user_dict['verification_summary'] = self.get_verification_summary()
        
        return user_dict
    
    @classmethod
    def find_by_email(cls, email):
        """Find user by email address."""
        return cls.query.filter_by(email=email.lower().strip()).first()
    
    @classmethod
    def find_by_wallet_address(cls, wallet_address):
        """Find user by wallet address."""
        return cls.query.filter_by(wallet_address=wallet_address).first()
    
    @classmethod
    def find_verified_users(cls):
        """Find all verified users."""
        return cls.query.filter_by(is_verified=True).all()
    
    @classmethod
    def find_by_kyc_status(cls, status):
        """Find users by KYC status."""
        return cls.query.filter_by(kyc_status=status).all()
    
    @staticmethod
    def validate_email(email):
        """Validate email format."""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_password(password):
        """Validate password strength."""
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        
        if not any(c.isupper() for c in password):
            return False, "Password must contain at least one uppercase letter"
        
        if not any(c.islower() for c in password):
            return False, "Password must contain at least one lowercase letter"
        
        if not any(c.isdigit() for c in password):
            return False, "Password must contain at least one digit"
        
        special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
        if not any(c in special_chars for c in password):
            return False, "Password must contain at least one special character"
        
        return True, "Password is valid"


class APIKey(BaseModel):
    """API Key model for programmatic access."""
    
    __tablename__ = 'api_keys'
    
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    key_hash = db.Column(db.String(255), nullable=False, unique=True, index=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True)
    last_used = db.Column(db.DateTime, nullable=True)
    permissions = db.Column(db.JSON, nullable=True)  # List of allowed operations
    
    def __init__(self, user_id, name, key, **kwargs):
        """Initialize API key."""
        super().__init__(**kwargs)
        self.user_id = user_id
        self.name = name
        self.key_hash = generate_password_hash(key)
    
    def check_key(self, key):
        """Check if provided key is correct."""
        return check_password_hash(self.key_hash, key)
    
    def is_expired(self):
        """Check if API key is expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
    
    def record_usage(self):
        """Record API key usage."""
        self.last_used = datetime.utcnow()
        self.save()
    
    def to_dict(self, exclude_fields=None):
        """Convert to dictionary, excluding sensitive data."""
        exclude_fields = (exclude_fields or []) + ['key_hash']
        return super().to_dict(exclude_fields=exclude_fields)


# Event listeners
@event.listens_for(User, 'before_insert')
def user_before_insert(mapper, connection, target):
    """Handle user before insert events."""
    # Ensure email is lowercase
    target.email = target.email.lower().strip()


@event.listens_for(User, 'before_update')
def user_before_update(mapper, connection, target):
    """Handle user before update events."""
    # Ensure email is lowercase
    target.email = target.email.lower().strip()