"""
Authentication routes for KYC Verification API.

This module handles user authentication, registration, and account management.
"""

import uuid
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token, jwt_required, 
    get_jwt_identity, get_jwt
)
from werkzeug.security import check_password_hash
import logging

from ..models import db, User, APIKey

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user."""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['email', 'password', 'first_name', 'last_name']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'error': {
                        'code': 'MISSING_FIELD',
                        'message': f'Missing required field: {field}'
                    }
                }), 400
        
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
            last_name=last_name,
            phone_number=data.get('phone_number'),
            date_of_birth=data.get('date_of_birth')
        )
        
        user.save()
        
        # Create access token
        access_token = create_access_token(
            identity=user.id,
            additional_claims={
                'email': user.email,
                'is_admin': user.is_admin,
                'kyc_status': user.kyc_status
            }
        )
        
        refresh_token = create_refresh_token(identity=user.id)
        
        logger.info(f"New user registered: {email}")
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict(),
            'tokens': {
                'access_token': access_token,
                'refresh_token': refresh_token
            }
        }), 201
    
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'REGISTRATION_FAILED',
                'message': 'Registration failed'
            }
        }), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return access token."""
    try:
        data = request.get_json()
        
        if not data.get('email') or not data.get('password'):
            return jsonify({
                'error': {
                    'code': 'MISSING_CREDENTIALS',
                    'message': 'Email and password are required'
                }
            }), 400
        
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
        
        # Check if account is locked
        if user.is_account_locked():
            return jsonify({
                'error': {
                    'code': 'ACCOUNT_LOCKED',
                    'message': 'Account is temporarily locked due to too many failed login attempts'
                }
            }), 423
        
        # Check if account is active
        if not user.is_active:
            return jsonify({
                'error': {
                    'code': 'ACCOUNT_DISABLED',
                    'message': 'Account is disabled'
                }
            }), 403
        
        # Verify password
        password_ok = False
        try:
            password_ok = user.check_password(password)
        except Exception as e:
            logger.error(f"Password check exception for {email}: {e}")
            password_ok = False
        if not password_ok:
            logger.info(f"Login failed password mismatch for {email}")
            user.increment_login_attempts()
            return jsonify({
                'error': {
                    'code': 'INVALID_CREDENTIALS',
                    'message': 'Invalid email or password'
                }
            }), 401
        
        # Record successful login
        user.record_login()
        
        # Create tokens
        access_token = create_access_token(
            identity=user.id,
            additional_claims={
                'email': user.email,
                'is_admin': user.is_admin,
                'kyc_status': user.kyc_status
            }
        )
        
        refresh_token = create_refresh_token(identity=user.id)
        
        logger.info(f"User logged in: {email}")
        
        return jsonify({
            'message': 'Login successful',
            'user': user.to_dict(),
            'tokens': {
                'access_token': access_token,
                'refresh_token': refresh_token
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'LOGIN_FAILED',
                'message': 'Login failed'
            }
        }), 500


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token using refresh token."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user or not user.is_active:
            return jsonify({
                'error': {
                    'code': 'INVALID_USER',
                    'message': 'User not found or inactive'
                }
            }), 401
        
        # Create new access token
        access_token = create_access_token(
            identity=user.id,
            additional_claims={
                'email': user.email,
                'is_admin': user.is_admin,
                'kyc_status': user.kyc_status
            }
        )
        
        return jsonify({
            'access_token': access_token
        }), 200
    
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'REFRESH_FAILED',
                'message': 'Token refresh failed'
            }
        }), 500


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get current user profile."""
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
            'user': user.to_dict()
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
    """Update current user profile."""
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
        
        data = request.get_json()
        
        # Update allowed fields
        updatable_fields = [
            'first_name', 'last_name', 'phone_number', 'date_of_birth',
            'address_line1', 'address_line2', 'city', 'state',
            'postal_code', 'country'
        ]

        # Map plaintext fields to encrypted storage columns where applicable
        encrypted_field_map = {
            'phone_number': 'phone_number_encrypted',
            'date_of_birth': 'date_of_birth_encrypted',
            'address_line1': 'address_line1_encrypted',
            'address_line2': 'address_line2_encrypted',
            'postal_code': 'postal_code_encrypted',
        }

        for field in updatable_fields:
            if field in data:
                target_attr = encrypted_field_map.get(field, field)
                setattr(user, target_attr, data[field])
        
        user.save()
        
        logger.info(f"Profile updated for user: {user.email}")
        
        return jsonify({
            'message': 'Profile updated successfully',
            'user': user.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Update profile error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'PROFILE_UPDATE_FAILED',
                'message': 'Failed to update profile'
            }
        }), 500


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password."""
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
        
        data = request.get_json()
        
        if not data.get('current_password') or not data.get('new_password'):
            return jsonify({
                'error': {
                    'code': 'MISSING_PASSWORDS',
                    'message': 'Current password and new password are required'
                }
            }), 400
        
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
        
        # Update password
        user.set_password(data['new_password'])
        user.save()
        
        logger.info(f"Password changed for user: {user.email}")
        
        return jsonify({
            'message': 'Password changed successfully'
        }), 200
    
    except Exception as e:
        logger.error(f"Change password error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'PASSWORD_CHANGE_FAILED',
                'message': 'Failed to change password'
            }
        }), 500


@auth_bp.route('/api-keys', methods=['GET'])
@jwt_required()
def get_api_keys():
    """Get user's API keys."""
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
        
        api_keys = [key.to_dict() for key in user.api_keys]
        
        return jsonify({
            'api_keys': api_keys
        }), 200
    
    except Exception as e:
        logger.error(f"Get API keys error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'API_KEYS_FETCH_FAILED',
                'message': 'Failed to fetch API keys'
            }
        }), 500


@auth_bp.route('/api-keys', methods=['POST'])
@jwt_required()
def create_api_key():
    """Create new API key."""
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
        
        data = request.get_json()
        
        if not data.get('name'):
            return jsonify({
                'error': {
                    'code': 'MISSING_NAME',
                    'message': 'API key name is required'
                }
            }), 400
        
        # Generate API key
        api_key_value = f"kyc_{uuid.uuid4().hex}"
        
        # Create API key record
        api_key = APIKey(
            user_id=user.id,
            name=data['name'],
            key=api_key_value,
            permissions=data.get('permissions', []),
            expires_at=data.get('expires_at')
        )
        
        api_key.save()
        
        logger.info(f"API key created for user: {user.email}")
        
        # Return the actual key value only once
        result = api_key.to_dict()
        result['key'] = api_key_value
        
        return jsonify({
            'message': 'API key created successfully',
            'api_key': result
        }), 201
    
    except Exception as e:
        logger.error(f"Create API key error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'API_KEY_CREATION_FAILED',
                'message': 'Failed to create API key'
            }
        }), 500


@auth_bp.route('/api-keys/<key_id>', methods=['DELETE'])
@jwt_required()
def delete_api_key(key_id):
    """Delete API key."""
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
        
        api_key = APIKey.query.filter_by(id=key_id, user_id=user.id).first()
        
        if not api_key:
            return jsonify({
                'error': {
                    'code': 'API_KEY_NOT_FOUND',
                    'message': 'API key not found'
                }
            }), 404
        
        api_key.delete()
        
        logger.info(f"API key deleted for user: {user.email}")
        
        return jsonify({
            'message': 'API key deleted successfully'
        }), 200
    
    except Exception as e:
        logger.error(f"Delete API key error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'API_KEY_DELETION_FAILED',
                'message': 'Failed to delete API key'
            }
        }), 500


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user (token blacklisting would be implemented here)."""
    try:
        # In a production system, you would add the token to a blacklist
        # For now, we'll just return a success message
        
        logger.info("User logged out")
        
        return jsonify({
            'message': 'Logged out successfully'
        }), 200
    
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'LOGOUT_FAILED',
                'message': 'Logout failed'
            }
        }), 500