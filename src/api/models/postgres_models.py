"""
PostgreSQL models with encryption for KYC Verification system.

This module defines models optimized for PostgreSQL with encrypted sensitive data storage.
"""

import os
import json
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from cryptography.fernet import Fernet
import secrets
import logging

from .database import db, BaseModel

logger = logging.getLogger(__name__)


class EncryptionManager:
    """Manages encryption and decryption of sensitive data."""
    
    def __init__(self, encryption_key=None):
        if encryption_key:
            self.fernet = Fernet(encryption_key)
        else:
            # Generate a key from environment or create new one
            key = os.environ.get('ENCRYPTION_KEY')
            if not key:
                key = Fernet.generate_key()
                logger.warning("No ENCRYPTION_KEY found in environment. Using temporary key.")
            else:
                key = key.encode() if isinstance(key, str) else key
            self.fernet = Fernet(key)
    
    def encrypt(self, data: str) -> str:
        """Encrypt string data."""
        if not data:
            return data
        return self.fernet.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt string data."""
        if not encrypted_data:
            return encrypted_data
        try:
            return self.fernet.decrypt(encrypted_data.encode()).decode()
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            return None


# Initialize global encryption manager
encryption_manager = EncryptionManager()


class User(BaseModel):
    """Enhanced User model with PostgreSQL optimizations and encryption."""
    
    __tablename__ = 'users'
    
    # Basic information (encrypted sensitive fields)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    
    # Encrypted sensitive information
    phone_number_encrypted = db.Column(db.Text, nullable=True)  # Encrypted
    date_of_birth_encrypted = db.Column(db.Text, nullable=True)  # Encrypted
    ssn_encrypted = db.Column(db.Text, nullable=True)  # Encrypted
    
    # Profile information (some encrypted)
    profile_picture = db.Column(db.String(500), nullable=True)
    address_line1_encrypted = db.Column(db.Text, nullable=True)  # Encrypted
    address_line2_encrypted = db.Column(db.Text, nullable=True)  # Encrypted
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    postal_code_encrypted = db.Column(db.Text, nullable=True)  # Encrypted
    country = db.Column(db.String(100), nullable=True)
    
    # Account status
    is_active = db.Column(db.Boolean, default=True, nullable=False, index=True)
    is_verified = db.Column(db.Boolean, default=False, nullable=False, index=True)
    is_admin = db.Column(db.Boolean, default=False, nullable=False, index=True)
    email_verified = db.Column(db.Boolean, default=False, nullable=False)
    phone_verified = db.Column(db.Boolean, default=False, nullable=False)
    
    # KYC status
    kyc_status = db.Column(db.String(20), default='pending', nullable=False, index=True)
    kyc_level = db.Column(db.Integer, default=0, nullable=False, index=True)
    risk_score = db.Column(db.Numeric(5, 2), default=0.0, nullable=False)
    
    # Blockchain (encrypted)
    wallet_address = db.Column(db.String(42), unique=True, nullable=True, index=True)
    private_key_encrypted = db.Column(db.Text, nullable=True)  # Encrypted
    
    # Authentication and security
    last_login = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    login_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    password_reset_token = db.Column(db.String(255), nullable=True, index=True)
    password_reset_expires = db.Column(db.DateTime(timezone=True), nullable=True)
    email_verification_token = db.Column(db.String(255), nullable=True, index=True)
    two_fa_secret_encrypted = db.Column(db.Text, nullable=True)  # Encrypted
    two_fa_enabled = db.Column(db.Boolean, default=False, nullable=False)
    
    # Audit trail
    last_password_change = db.Column(db.DateTime(timezone=True), nullable=True)
    login_count = db.Column(db.Integer, default=0, nullable=False)
    
    def __init__(self, email: str, password: str, first_name: str, last_name: str, **kwargs):
        """Initialize user with required fields."""
        super().__init__(**kwargs)
        self.email = email.lower().strip()
        self.first_name = first_name.strip()
        self.last_name = last_name.strip()
        self.set_password(password)
        self.last_password_change = datetime.utcnow()
    
    def __repr__(self):
        return f'<User {self.email}>'
    
    def set_password(self, password: str):
        """Set password hash."""
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)
        self.last_password_change = datetime.utcnow()
    
    def check_password(self, password: str) -> bool:
        """Check if password is correct."""
        return check_password_hash(self.password_hash, password)
    
    # Encrypted field properties
    @property
    def phone_number(self) -> Optional[str]:
        """Get decrypted phone number."""
        if self.phone_number_encrypted:
            return encryption_manager.decrypt(self.phone_number_encrypted)
        return None
    
    @phone_number.setter
    def phone_number(self, value: str):
        """Set encrypted phone number."""
        if value:
            self.phone_number_encrypted = encryption_manager.encrypt(value)
        else:
            self.phone_number_encrypted = None
    
    @property
    def date_of_birth(self) -> Optional[str]:
        """Get decrypted date of birth."""
        if self.date_of_birth_encrypted:
            return encryption_manager.decrypt(self.date_of_birth_encrypted)
        return None
    
    @date_of_birth.setter
    def date_of_birth(self, value: str):
        """Set encrypted date of birth."""
        if value:
            self.date_of_birth_encrypted = encryption_manager.encrypt(value)
        else:
            self.date_of_birth_encrypted = None
    
    @property
    def ssn(self) -> Optional[str]:
        """Get decrypted SSN."""
        if self.ssn_encrypted:
            return encryption_manager.decrypt(self.ssn_encrypted)
        return None
    
    @ssn.setter
    def ssn(self, value: str):
        """Set encrypted SSN."""
        if value:
            self.ssn_encrypted = encryption_manager.encrypt(value)
        else:
            self.ssn_encrypted = None
    
    @property
    def address_line1(self) -> Optional[str]:
        """Get decrypted address line 1."""
        if self.address_line1_encrypted:
            return encryption_manager.decrypt(self.address_line1_encrypted)
        return None
    
    @address_line1.setter
    def address_line1(self, value: str):
        """Set encrypted address line 1."""
        if value:
            self.address_line1_encrypted = encryption_manager.encrypt(value)
        else:
            self.address_line1_encrypted = None
    
    @property
    def address_line2(self) -> Optional[str]:
        """Get decrypted address line 2."""
        if self.address_line2_encrypted:
            return encryption_manager.decrypt(self.address_line2_encrypted)
        return None
    
    @address_line2.setter
    def address_line2(self, value: str):
        """Set encrypted address line 2."""
        if value:
            self.address_line2_encrypted = encryption_manager.encrypt(value)
        else:
            self.address_line2_encrypted = None
    
    @property
    def postal_code(self) -> Optional[str]:
        """Get decrypted postal code."""
        if self.postal_code_encrypted:
            return encryption_manager.decrypt(self.postal_code_encrypted)
        return None
    
    @postal_code.setter
    def postal_code(self, value: str):
        """Set encrypted postal code."""
        if value:
            self.postal_code_encrypted = encryption_manager.encrypt(value)
        else:
            self.postal_code_encrypted = None
    
    @property
    def private_key(self) -> Optional[str]:
        """Get decrypted private key."""
        if self.private_key_encrypted:
            return encryption_manager.decrypt(self.private_key_encrypted)
        return None
    
    @private_key.setter
    def private_key(self, value: str):
        """Set encrypted private key."""
        if value:
            self.private_key_encrypted = encryption_manager.encrypt(value)
        else:
            self.private_key_encrypted = None
    
    # Utility methods
    def get_full_name(self) -> str:
        """Get user's full name."""
        return f"{self.first_name} {self.last_name}"
    
    def get_initials(self) -> str:
        """Get user's initials."""
        return f"{self.first_name[0]}{self.last_name[0]}".upper()
    
    def is_account_locked(self) -> bool:
        """Check if account is locked."""
        if self.locked_until is None:
            return False
        return datetime.utcnow() < self.locked_until
    
    def lock_account(self, duration_minutes: int = 30):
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
        if self.login_attempts >= 5:  # Lock after 5 failed attempts
            self.lock_account(30)  # Lock for 30 minutes
        self.save()
    
    def reset_login_attempts(self):
        """Reset login attempts on successful login."""
        self.login_attempts = 0
        self.last_login = datetime.utcnow()
        self.login_count += 1
        self.save()
    
    def generate_reset_token(self) -> str:
        """Generate password reset token."""
        token = secrets.token_urlsafe(32)
        self.password_reset_token = token
        self.password_reset_expires = datetime.utcnow() + timedelta(hours=1)
        self.save()
        return token
    
    def verify_reset_token(self, token: str) -> bool:
        """Verify password reset token."""
        if (self.password_reset_token == token and 
            self.password_reset_expires and 
            self.password_reset_expires > datetime.utcnow()):
            return True
        return False
    
    def clear_reset_token(self):
        """Clear password reset token."""
        self.password_reset_token = None
        self.password_reset_expires = None
        self.save()
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format."""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_password(password: str) -> tuple[bool, str]:
        """Validate password strength."""
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        
        if not any(c.isupper() for c in password):
            return False, "Password must contain at least one uppercase letter"
        
        if not any(c.islower() for c in password):
            return False, "Password must contain at least one lowercase letter"
        
        if not any(c.isdigit() for c in password):
            return False, "Password must contain at least one digit"
        
        if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in password):
            return False, "Password must contain at least one special character"
        
        return True, "Password is valid"
    
    @classmethod
    def find_by_email(cls, email: str):
        """Find user by email."""
        return cls.query.filter_by(email=email.lower().strip()).first()
    
    @classmethod
    def find_by_reset_token(cls, token: str):
        """Find user by reset token."""
        return cls.query.filter_by(password_reset_token=token).first()
    
    def to_dict(self, exclude_fields=None, include_sensitive=False):
        """Convert user to dictionary."""
        exclude_fields = exclude_fields or []
        exclude_fields.extend(['password_hash', 'password_reset_token'])
        
        if not include_sensitive:
            exclude_fields.extend([
                'ssn_encrypted', 'phone_number_encrypted', 'date_of_birth_encrypted',
                'address_line1_encrypted', 'address_line2_encrypted', 'postal_code_encrypted',
                'private_key_encrypted', 'two_fa_secret_encrypted'
            ])
        
        result = super().to_dict(exclude_fields)
        
        # Add decrypted fields if requested
        if include_sensitive:
            result.update({
                'phone_number': self.phone_number,
                'date_of_birth': self.date_of_birth,
                'address_line1': self.address_line1,
                'address_line2': self.address_line2,
                'postal_code': self.postal_code,
            })
        
        return result


class TokenBlacklist(BaseModel):
    """Model to store blacklisted JWT tokens."""
    
    __tablename__ = 'token_blacklist'
    
    jti = db.Column(db.String(36), unique=True, nullable=False, index=True)
    token_type = db.Column(db.String(10), nullable=False)  # 'access' or 'refresh'
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False, index=True)
    revoked_at = db.Column(db.DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    
    def __init__(self, jti: str, token_type: str, user_id: str, expires_at: datetime):
        """Initialize blacklisted token."""
        super().__init__()
        self.jti = jti
        self.token_type = token_type
        self.user_id = user_id
        self.expires_at = expires_at
    
    @classmethod
    def is_token_revoked(cls, jti: str) -> bool:
        """Check if token is revoked."""
        token = cls.query.filter_by(jti=jti).first()
        return token is not None
    
    @classmethod
    def revoke_token(cls, jti: str, token_type: str, user_id: str, expires_at: datetime):
        """Revoke a token."""
        if not cls.is_token_revoked(jti):
            blacklisted_token = cls(jti, token_type, user_id, expires_at)
            blacklisted_token.save()
    
    @classmethod
    def cleanup_expired_tokens(cls):
        """Remove expired tokens from blacklist."""
        expired_tokens = cls.query.filter(cls.expires_at < datetime.utcnow()).all()
        for token in expired_tokens:
            token.delete()
        
        return len(expired_tokens)


# Add indexes for better performance
db.Index('idx_users_email_active', User.email, User.is_active)
db.Index('idx_users_kyc_status_level', User.kyc_status, User.kyc_level)
db.Index('idx_users_last_login', User.last_login)
db.Index('idx_token_blacklist_jti_expires', TokenBlacklist.jti, TokenBlacklist.expires_at)