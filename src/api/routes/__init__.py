"""
Routes package initialization.

This module provides centralized imports for all API routes.
"""

from .auth_routes import auth_bp
from .document_routes import document_bp
from .verification_routes import verification_bp
from .blockchain_routes import blockchain_bp
from .admin_routes import admin_bp

__all__ = [
    'auth_bp',
    'document_bp',
    'verification_bp',
    'blockchain_bp',
    'admin_bp'
]