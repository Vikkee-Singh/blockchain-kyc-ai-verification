"""
PostgreSQL Authentication routes for KYC Verification API.

This module handles user authentication, registration, and account management
with PostgreSQL and encrypted sensitive data storage.
"""

import os
import uuid
import secrets
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token, jwt_required, 
    get_jwt_identity, get_jwt, verify_jwt_in_request
)
from werkzeug.security import check_password_hash
import logging
import re

try:
    from ..models.postgres_models import User, TokenBlacklist
    from ..models.database import db
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False
    logging.warning("PostgreSQL models not available. Using fallback authentication.")

logger = logging.getLogger(__name__)

postgres_auth_bp = Blueprint('postgres_auth', __name__)


def validate_request_data(required_fields):
    """Validate request data and return parsed JSON."""
    if not request.is_json:
        return None, jsonify({
            'error': {
                'code': 'INVALID_CONTENT_TYPE',
                'message': 'Content-Type must be application/json'
            }
        }), 400
    
    data = request.get_json()
    if not data:
        return None, jsonify({
            'error': {
                'code': 'INVALID_JSON',
                'message': 'Invalid JSON data'
            }
        }), 400
    
    # Check required fields
    for field in required_fields:
        if not data.get(field):
            return None, jsonify({
                'error': {
                    'code': 'MISSING_FIELD',
                    'message': f'Missing required field: {field}'
                }
            }), 400
    
    return data, None, None


@postgres_auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user with encrypted sensitive data."""
    if not POSTGRES_AVAILABLE:
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available'
            }
        }), 503
    
    try:
        # Validate request data
        data, error_response, status_code = validate_request_data([
            'email', 'password', 'first_name', 'last_name'
        ])
        if error_response:
            return error_response, status_code
        
        email = data['email'].lower().strip()
        password = data['password']
        first_name = data['first_name'].strip()
        last_name = data['last_name'].strip()
        
        # Validate email format
        if not User.validate_email(email):
            return jsonify({
                'error': {
                    'code': 'INVALID_EMAIL',
                    'message': 'Invalid email format'
                }
            }), 400
        
        # Validate password strength
        is_valid, message = User.validate_password(password)
        if not is_valid:
            return jsonify({
                'error': {
                    'code': 'WEAK_PASSWORD',
                    'message': message
                }
            }), 400
        
        # Check if user already exists
        existing_user = User.find_by_email(email)
        if existing_user:
            return jsonify({
                'error': {
                    'code': 'USER_EXISTS',
                    'message': 'User with this email already exists'
                }
            }), 409
        
        # Create new user
        user = User(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        
        # Set encrypted sensitive data if provided
        if data.get('phone_number'):
            user.phone_number = data['phone_number']
        if data.get('date_of_birth'):
            user.date_of_birth = data['date_of_birth']
        if data.get('ssn'):
            user.ssn = data['ssn']
        if data.get('address_line1'):
            user.address_line1 = data['address_line1']
        if data.get('address_line2'):
            user.address_line2 = data['address_line2']
        if data.get('postal_code'):
            user.postal_code = data['postal_code']
        
        # Set non-sensitive profile data
        if data.get('city'):
            user.city = data['city']
        if data.get('state'):
            user.state = data['state']
        if data.get('country'):
            user.country = data['country']
        
        user.save()
        
        # Create JWT tokens
        access_token = create_access_token(
            identity=user.id,
            additional_claims={
                'email': user.email,
                'is_admin': user.is_admin,
                'kyc_status': user.kyc_status,
                'kyc_level': user.kyc_level,
                'is_verified': user.is_verified
            }
        )
        
        refresh_token = create_refresh_token(identity=user.id)
        
        logger.info(f"New user registered: {email}")
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict(exclude_fields=['password_hash']),
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer'
        }), 201
        
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        db.session.rollback()
        return jsonify({
            'error': {
                'code': 'REGISTRATION_FAILED',
                'message': 'Registration failed. Please try again.'
            }
        }), 500


@postgres_auth_bp.route('/login', methods=['POST'])
def login():
    """Login user and return JWT tokens."""
    if not POSTGRES_AVAILABLE:
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available'
            }
        }), 503
    
    try:
        # Validate request data
        data, error_response, status_code = validate_request_data(['email', 'password'])
        if error_response:
            return error_response, status_code
        
        email = data['email'].lower().strip()
        password = data['password']
        
        # Find user
        user = User.find_by_email(email)
        if not user:
            return jsonify({
                'error': {
                    'code': 'INVALID_CREDENTIALS',
                    'message': 'Invalid email or password'
                }
            }), 401
        
        # Check if account is active
        if not user.is_active:
            return jsonify({
                'error': {
                    'code': 'ACCOUNT_DISABLED',
                    'message': 'Account has been disabled'
                }
            }), 401
        
        # Check if account is locked
        if user.is_account_locked():
            return jsonify({
                'error': {
                    'code': 'ACCOUNT_LOCKED',
                    'message': f'Account is locked until {user.locked_until.isoformat()}'
                }
            }), 401
        
        # Verify password
        if not user.check_password(password):
            user.increment_login_attempts()
            return jsonify({
                'error': {
                    'code': 'INVALID_CREDENTIALS',
                    'message': 'Invalid email or password'
                }
            }), 401
        
        # Reset login attempts on successful login
        user.reset_login_attempts()
        
        # Create JWT tokens
        access_token = create_access_token(
            identity=user.id,
            additional_claims={
                'email': user.email,
                'is_admin': user.is_admin,
                'kyc_status': user.kyc_status,
                'kyc_level': user.kyc_level,
                'is_verified': user.is_verified,
                'email_verified': user.email_verified
            }
        )
        
        refresh_token = create_refresh_token(identity=user.id)
        
        logger.info(f"User logged in: {email}")
        
        return jsonify({
            'message': 'Login successful',
            'user': user.to_dict(exclude_fields=['password_hash']),
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer'
        }), 200
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'LOGIN_FAILED',
                'message': 'Login failed. Please try again.'
            }
        }), 500


@postgres_auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token."""
    if not POSTGRES_AVAILABLE:
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available'
            }
        }), 503
    
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user or not user.is_active:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found or inactive'
                }
            }), 404
        
        # Create new access token
        access_token = create_access_token(
            identity=user.id,
            additional_claims={
                'email': user.email,
                'is_admin': user.is_admin,
                'kyc_status': user.kyc_status,
                'kyc_level': user.kyc_level,
                'is_verified': user.is_verified,
                'email_verified': user.email_verified
            }
        )
        
        return jsonify({
            'access_token': access_token,
            'token_type': 'Bearer'
        }), 200
        
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'REFRESH_FAILED',
                'message': 'Token refresh failed'
            }
        }), 500


@postgres_auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user and blacklist token."""
    if not POSTGRES_AVAILABLE:
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available'
            }
        }), 503
    
    try:
        token = get_jwt()
        jti = token['jti']
        token_type = token['type']
        user_id = get_jwt_identity()
        exp_timestamp = token['exp']
        expires_at = datetime.fromtimestamp(exp_timestamp)
        
        # Add token to blacklist
        TokenBlacklist.revoke_token(jti, token_type, user_id, expires_at)
        
        logger.info(f"User logged out: {user_id}")
        
        return jsonify({
            'message': 'Successfully logged out'
        }), 200
        
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'LOGOUT_FAILED',
                'message': 'Logout failed'
            }
        }), 500


@postgres_auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get user profile."""
    if not POSTGRES_AVAILABLE:
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available'
            }
        }), 503
    
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        return jsonify({
            'user': user.to_dict(include_sensitive=True, exclude_fields=['password_hash'])
        }), 200
        
    except Exception as e:
        logger.error(f"Get profile error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'PROFILE_FETCH_FAILED',
                'message': 'Failed to fetch profile'
            }
        }), 500


@postgres_auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile."""
    if not POSTGRES_AVAILABLE:
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available'
            }
        }), 503
    
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        data = request.get_json() or {}
        
        # Update basic info (non-encrypted)
        if 'first_name' in data:
            user.first_name = data['first_name'].strip()
        if 'last_name' in data:
            user.last_name = data['last_name'].strip()
        if 'city' in data:
            user.city = data['city']
        if 'state' in data:
            user.state = data['state']
        if 'country' in data:
            user.country = data['country']
        
        # Update encrypted sensitive info
        if 'phone_number' in data:
            user.phone_number = data['phone_number']
        if 'date_of_birth' in data:
            user.date_of_birth = data['date_of_birth']
        if 'address_line1' in data:
            user.address_line1 = data['address_line1']
        if 'address_line2' in data:
            user.address_line2 = data['address_line2']
        if 'postal_code' in data:
            user.postal_code = data['postal_code']
        
        user.save()
        
        logger.info(f"Profile updated for user: {user.email}")
        
        return jsonify({
            'message': 'Profile updated successfully',
            'user': user.to_dict(include_sensitive=True, exclude_fields=['password_hash'])
        }), 200
        
    except Exception as e:
        logger.error(f"Update profile error: {str(e)}")
        db.session.rollback()
        return jsonify({
            'error': {
                'code': 'PROFILE_UPDATE_FAILED',
                'message': 'Failed to update profile'
            }
        }), 500


@postgres_auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password."""
    if not POSTGRES_AVAILABLE:
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available'
            }
        }), 503
    
    try:
        # Validate request data
        data, error_response, status_code = validate_request_data([
            'current_password', 'new_password'
        ])
        if error_response:
            return error_response, status_code
        
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        # Verify current password
        if not user.check_password(data['current_password']):
            return jsonify({
                'error': {
                    'code': 'INVALID_PASSWORD',
                    'message': 'Current password is incorrect'
                }
            }), 400
        
        # Validate new password
        is_valid, message = User.validate_password(data['new_password'])
        if not is_valid:
            return jsonify({
                'error': {
                    'code': 'WEAK_PASSWORD',
                    'message': message
                }
            }), 400
        
        # Set new password
        user.set_password(data['new_password'])
        user.save()
        
        logger.info(f"Password changed for user: {user.email}")
        
        return jsonify({
            'message': 'Password changed successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Change password error: {str(e)}")
        db.session.rollback()
        return jsonify({
            'error': {
                'code': 'PASSWORD_CHANGE_FAILED',
                'message': 'Failed to change password'
            }
        }), 500


@postgres_auth_bp.route('/verify-token', methods=['POST'])
@jwt_required()
def verify_token():
    """Verify JWT token validity."""
    if not POSTGRES_AVAILABLE:
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available'
            }
        }), 503
    
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user or not user.is_active:
            return jsonify({
                'error': {
                    'code': 'INVALID_TOKEN',
                    'message': 'Token is invalid or user is inactive'
                }
            }), 401
        
        token = get_jwt()
        
        return jsonify({
            'valid': True,
            'user_id': current_user_id,
            'email': user.email,
            'token_claims': {
                'is_admin': token.get('is_admin', False),
                'kyc_status': token.get('kyc_status', 'pending'),
                'kyc_level': token.get('kyc_level', 0),
                'is_verified': token.get('is_verified', False)
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Token verification error: {str(e)}")
        return jsonify({
            'valid': False,
            'error': 'Token verification failed'
        }), 401


# Token blacklist checker for JWT
def check_if_token_revoked(jwt_header, jwt_payload):
    """Check if JWT token is in blacklist."""
    if not POSTGRES_AVAILABLE:
        return False
    
    jti = jwt_payload['jti']
    return TokenBlacklist.is_token_revoked(jti)


# Health check endpoint
@postgres_auth_bp.route('/health', methods=['GET'])
def health_check():
    """Health check for PostgreSQL authentication service."""
    try:
        if not POSTGRES_AVAILABLE:
            return jsonify({
                'status': 'unavailable',
                'message': 'PostgreSQL authentication service is not available',
                'postgres_available': False
            }), 503
        
        # Test database connection
        db.session.execute('SELECT 1')
        
        return jsonify({
            'status': 'healthy',
            'message': 'PostgreSQL authentication service is running',
            'postgres_available': True,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return jsonify({
            'status': 'unhealthy',
            'message': 'Service is experiencing issues',
            'error': str(e),
            'postgres_available': POSTGRES_AVAILABLE
        }), 503