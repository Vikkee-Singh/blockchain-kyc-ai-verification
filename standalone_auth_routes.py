"""
Standalone PostgreSQL Authentication routes for KYC Verification API.

This module handles user authentication, registration, and account management
with PostgreSQL and encrypted sensitive data storage.
"""

import uuid
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token, jwt_required, 
    get_jwt_identity, get_jwt
)
import logging

from standalone_postgres_models import User, TokenBlacklist, db

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__)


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


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user with encrypted sensitive data."""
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
        if data.get('address_line1'):
            user.address_line1 = data['address_line1']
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


@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user and return JWT tokens."""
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


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get user profile."""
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


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile."""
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


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user and blacklist token."""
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


@auth_bp.route('/verify-token', methods=['POST'])
@jwt_required()
def verify_token():
    """Verify JWT token validity."""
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


# Health check for auth routes
@auth_bp.route('/health', methods=['GET'])
def auth_health():
    """Health check for authentication service."""
    try:
        # Test database connection
        db.session.execute('SELECT 1')
        
        return jsonify({
            'status': 'healthy',
            'message': 'PostgreSQL authentication service is running',
            'postgres_available': True,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Auth health check failed: {str(e)}")
        return jsonify({
            'status': 'unhealthy',
            'message': 'Authentication service is experiencing issues',
            'error': str(e),
            'postgres_available': False
        }), 503