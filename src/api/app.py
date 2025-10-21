"""
Main Flask Application for KYC Verification API

This module contains the main Flask application that serves as the backend API
for the KYC verification system.
"""

import os
import sys
import logging
from pathlib import Path
from datetime import datetime, timedelta
import yaml
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
import redis
from celery import Celery

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ai_verification.document_processor import DocumentProcessor
from ai_verification.ocr_engine import OCREngine
from ai_verification.fraud_detector import FraudDetector
from blockchain.blockchain_client import BlockchainClient
from blockchain.ipfs_client import IPFSClient

# Import API routes
from routes.auth_routes import auth_bp
from routes.document_routes import document_bp
from routes.verification_routes import verification_bp
from routes.blockchain_routes import blockchain_bp
from routes.admin_routes import admin_bp

# Import database models
from models.database import db
from models.user import User
from models.document import Document
from models.verification import Verification

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_file="config/development.yaml"):
    """Load configuration from YAML file."""
    try:
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        logger.error(f"Configuration file {config_file} not found")
        return {}


def create_app(config_name='development'):
    """Create and configure Flask application."""
    app = Flask(__name__)
    
    # Load configuration
    config_file = f"config/{config_name}.yaml"
    config = load_config(config_file)
    
    # Flask configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-change-in-production')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
    
    # Database configuration
    database_url = os.getenv('DATABASE_URL', config.get('database', {}).get('url', 
                                                       'sqlite:///kyc_verification.db'))
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Upload configuration
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    app.config['UPLOAD_FOLDER'] = 'data/uploads'
    
    # Create upload directory
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Initialize extensions
    CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:3000"])
    jwt = JWTManager(app)
    db.init_app(app)
    
    # Initialize AI components
    app.document_processor = DocumentProcessor()
    app.ocr_engine = OCREngine()
    app.fraud_detector = FraudDetector()
    
    # Initialize blockchain components
    try:
        app.blockchain_client = BlockchainClient()
        app.ipfs_client = IPFSClient()
        logger.info("Blockchain and IPFS clients initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize blockchain components: {str(e)}")
        app.blockchain_client = None
        app.ipfs_client = None
    
    # Initialize Redis for caching and task queue
    redis_url = os.getenv('REDIS_URL', config.get('redis', {}).get('url', 'redis://localhost:6379'))
    try:
        app.redis_client = redis.from_url(redis_url)
        app.redis_client.ping()
        logger.info("Redis client initialized")
    except Exception as e:
        logger.warning(f"Redis not available: {str(e)}")
        app.redis_client = None
    
    # Initialize Celery for background tasks
    celery = Celery(
        app.import_name,
        backend=redis_url,
        broker=redis_url
    )
    celery.conf.update(app.config)
    app.celery = celery
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(document_bp, url_prefix='/api/v1/documents')
    app.register_blueprint(verification_bp, url_prefix='/api/v1/verification')
    app.register_blueprint(blockchain_bp, url_prefix='/api/v1/blockchain')
    app.register_blueprint(admin_bp, url_prefix='/api/v1/admin')
    
    # Error handlers
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Bad request',
                'details': str(error)
            }
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            'error': {
                'code': 'UNAUTHORIZED',
                'message': 'Authentication required',
                'details': 'Please provide a valid access token'
            }
        }), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            'error': {
                'code': 'FORBIDDEN',
                'message': 'Access forbidden',
                'details': 'You do not have permission to access this resource'
            }
        }), 403
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': 'Resource not found',
                'details': 'The requested resource was not found'
            }
        }), 404
    
    @app.errorhandler(413)
    def payload_too_large(error):
        return jsonify({
            'error': {
                'code': 'PAYLOAD_TOO_LARGE',
                'message': 'File too large',
                'details': 'Maximum file size is 16MB'
            }
        }), 413
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {str(error)}")
        return jsonify({
            'error': {
                'code': 'INTERNAL_SERVER_ERROR',
                'message': 'Internal server error',
                'details': 'An unexpected error occurred'
            }
        }), 500
    
    # Health check endpoint
    @app.route('/api/v1/health', methods=['GET'])
    def health_check():
        """Health check endpoint."""
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'version': '1.0.0',
            'services': {
                'database': 'unknown',
                'redis': 'unavailable' if app.redis_client is None else 'available',
                'blockchain': 'unavailable' if app.blockchain_client is None else 'available',
                'ipfs': 'unavailable' if app.ipfs_client is None else 'available'
            }
        }
        
        # Check database
        try:
            db.session.execute('SELECT 1')
            health_status['services']['database'] = 'available'
        except Exception:
            health_status['services']['database'] = 'unavailable'
        
        # Check Redis
        if app.redis_client:
            try:
                app.redis_client.ping()
                health_status['services']['redis'] = 'available'
            except Exception:
                health_status['services']['redis'] = 'unavailable'
        
        # Check blockchain
        if app.blockchain_client:
            try:
                network_info = app.blockchain_client.get_network_info()
                if network_info.get('success'):
                    health_status['services']['blockchain'] = 'available'
                else:
                    health_status['services']['blockchain'] = 'unavailable'
            except Exception:
                health_status['services']['blockchain'] = 'unavailable'
        
        # Check IPFS
        if app.ipfs_client:
            try:
                if app.ipfs_client.is_connected():
                    health_status['services']['ipfs'] = 'available'
                else:
                    health_status['services']['ipfs'] = 'unavailable'
            except Exception:
                health_status['services']['ipfs'] = 'unavailable'
        
        # Determine overall status
        unavailable_services = [k for k, v in health_status['services'].items() if v == 'unavailable']
        if unavailable_services:
            health_status['status'] = 'degraded'
            health_status['issues'] = f"Unavailable services: {', '.join(unavailable_services)}"
        
        return jsonify(health_status)
    
    # API info endpoint
    @app.route('/api/v1/info', methods=['GET'])
    def api_info():
        """API information endpoint."""
        return jsonify({
            'name': 'KYC Verification API',
            'version': '1.0.0',
            'description': 'Blockchain-powered KYC verification system with AI document analysis',
            'endpoints': {
                'authentication': '/api/v1/auth',
                'documents': '/api/v1/documents',
                'verification': '/api/v1/verification',
                'blockchain': '/api/v1/blockchain',
                'admin': '/api/v1/admin'
            },
            'documentation': '/docs',
            'health': '/api/v1/health'
        })
    
    # Create database tables
    with app.app_context():
        try:
            db.create_all()
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating database tables: {str(e)}")
    
    return app


# Celery task definitions
def make_celery(app):
    """Create Celery instance for background tasks."""
    celery = app.celery
    
    class ContextTask(celery.Task):
        """Make celery tasks work with Flask app context."""
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery


# Background task for document verification
@celery.task
def process_document_verification(document_id, user_id):
    """Background task to process document verification."""
    try:
        from models.document import Document
        from models.verification import Verification
        
        # Get document
        document = Document.query.get(document_id)
        if not document:
            logger.error(f"Document {document_id} not found")
            return
        
        # Update status to processing
        document.status = 'processing'
        db.session.commit()
        
        # Get Flask app instance
        app = create_app()
        
        with app.app_context():
            # Process document
            preprocessing_result = app.document_processor.preprocess_document(
                document.file_path, document.document_type
            )
            
            if not preprocessing_result['success']:
                document.status = 'failed'
                document.error_message = preprocessing_result.get('error', 'Preprocessing failed')
                db.session.commit()
                return
            
            # Extract text with OCR
            ocr_result = app.ocr_engine.extract_text(
                preprocessing_result['processed_images'][0]['image_path'],
                document.document_type
            )
            
            if not ocr_result['success']:
                document.status = 'failed'
                document.error_message = ocr_result.get('error', 'OCR failed')
                db.session.commit()
                return
            
            # Detect fraud
            fraud_result = app.fraud_detector.detect_fraud(
                document.file_path,
                ocr_result,
                document.document_type
            )
            
            if not fraud_result['success']:
                document.status = 'failed'
                document.error_message = fraud_result.get('error', 'Fraud detection failed')
                db.session.commit()
                return
            
            # Create verification record
            verification = Verification(
                document_id=document_id,
                user_id=user_id,
                is_verified=not fraud_result['is_fraudulent'],
                confidence_score=fraud_result['confidence_score'],
                fraud_indicators=fraud_result['fraud_indicators'],
                extracted_data=ocr_result.get('structured_data', {}),
                verification_details=fraud_result['analysis_details']
            )
            
            db.session.add(verification)
            
            # Update document status
            document.status = 'completed'
            document.verification_id = verification.id
            
            # Store on blockchain if available
            if app.blockchain_client and app.ipfs_client:
                try:
                    # Upload to IPFS
                    ipfs_result = app.ipfs_client.upload_document(
                        document.file_path,
                        metadata={
                            'document_type': document.document_type,
                            'user_id': str(user_id),
                            'verification_result': verification.is_verified
                        }
                    )
                    
                    if ipfs_result['success']:
                        # Store on blockchain
                        blockchain_result = app.blockchain_client.register_verification(
                            document.user.wallet_address,
                            document.document_hash,
                            ipfs_result['ipfs_hash'],
                            verification.is_verified,
                            document.document_type,
                            int(verification.confidence_score * 100)
                        )
                        
                        if blockchain_result['success']:
                            verification.blockchain_hash = blockchain_result['transaction_hash']
                            verification.ipfs_hash = ipfs_result['ipfs_hash']
                
                except Exception as e:
                    logger.error(f"Blockchain storage failed: {str(e)}")
            
            db.session.commit()
            logger.info(f"Document {document_id} verification completed")
    
    except Exception as e:
        logger.error(f"Error processing document {document_id}: {str(e)}")
        # Update document status to failed
        try:
            document = Document.query.get(document_id)
            if document:
                document.status = 'failed'
                document.error_message = str(e)
                db.session.commit()
        except Exception:
            pass


if __name__ == '__main__':
    # Create Flask app
    app = create_app()
    celery = make_celery(app)
    
    # Run development server
    port = int(os.getenv('PORT', 8000))
    debug = os.getenv('DEBUG', 'true').lower() == 'true'
    
    logger.info(f"Starting KYC Verification API on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)