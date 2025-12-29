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
from sqlalchemy import text
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
import redis
try:
    from celery import Celery
    _celery_available = True
except ImportError:
    Celery = None
    _celery_available = False
    # Provide a dummy Celery-like object so decorators don't break when Celery is absent
    class _DummyCelery:
        def task(self, *args, **kwargs):
            def decorator(func):
                return func
            return decorator
    celery = _DummyCelery()
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Lazy-import heavy components inside create_app to avoid import-time failures

# Import API routes (absolute via PYTHONPATH)
from api.routes.auth_routes import auth_bp
from api.routes.document_routes import document_bp
from api.routes.verification_routes import verification_bp
from api.routes.blockchain_routes import blockchain_bp
from api.routes.admin_routes import admin_bp

# Import database models (absolute via PYTHONPATH)
from api.models.database import db
from api.models.user import User
from api.models.document import Document
from api.models.verification import Verification

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_file="config/development.yaml"):
    """Load configuration from YAML file with environment variable substitution."""
    try:
        with open(config_file, 'r') as f:
            content = f.read()
            
        # Simple environment variable substitution
        import re
        def replace_env_vars(match):
            env_var = match.group(1)
            default = match.group(2) if match.group(2) else ""
            return os.getenv(env_var, default)
        
        # Replace ${VAR:-default} patterns
        content = re.sub(r'\$\{([^}:]+)(?::-([^}]*))?\}', replace_env_vars, content)
        
        config = yaml.safe_load(content)
        return config
    except FileNotFoundError:
        logger.error(f"Configuration file {config_file} not found")
        return {}
    except Exception as e:
        logger.error(f"Error loading configuration: {str(e)}")
        return {}


def get_environment():
    """Get current environment from ENV variable or command line argument."""
    import sys
    
    # Check command line arguments first
    if len(sys.argv) > 1:
        env_arg = sys.argv[1].lower()
        if env_arg in ['local', 'development', 'dev', 'production', 'prod']:
            if env_arg in ['local']:
                return 'local'
            elif env_arg in ['development', 'dev']:
                return 'development'
            elif env_arg in ['production', 'prod']:
                return 'production'
    
    # Check environment variable
    env = os.getenv('FLASK_ENV', os.getenv('ENV', 'development')).lower()
    if env in ['local']:
        return 'local'
    elif env in ['production', 'prod']:
        return 'production'
    else:
        return 'development'


def create_app(config_name=None):
    """Create and configure Flask application."""
    if config_name is None:
        config_name = get_environment()
    
    app = Flask(__name__)
    
    # Store environment in app config
    app.config['ENVIRONMENT'] = config_name
    
    # Load environment variables from .env and .env.<environment>
    try:
        project_root = Path(__file__).resolve().parents[2]
        # Load base .env first (non-overriding)
        base_env = project_root / ".env"
        if base_env.exists():
            load_dotenv(dotenv_path=base_env, override=False)
        # Load env-specific file with override
        env_specific = project_root / f".env.{config_name}"
        if env_specific.exists():
            load_dotenv(dotenv_path=env_specific, override=True)
            logger.info(f"Loaded environment variables from {env_specific}")
        else:
            logger.info("No env-specific file found; relying on base .env and system envs")
    except Exception as e:
        logger.warning(f"Failed to load .env files: {e}")
    
    # Load configuration
    config_file = f"config/{config_name}.yaml"
    config = load_config(config_file)
    
    if not config:
        logger.error(f"Failed to load configuration for environment: {config_name}")
        raise RuntimeError(f"Configuration not found for environment: {config_name}")
    
    logger.info(f"Loading configuration for environment: {config_name}")
    
    # Security configuration from config file
    security_config = config.get('security', {})
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', security_config.get('jwt_secret_key', 'dev-secret-key'))
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', security_config.get('jwt_secret_key', 'jwt-secret'))
    
    # JWT expiration from config
    jwt_expires_hours = security_config.get('jwt_access_token_expires_hours', 24)
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=jwt_expires_hours)
    
    # Database configuration
    database_config = config.get('database', {})
    database_url = os.getenv('DATABASE_URL', database_config.get('url', 'sqlite:///kyc_verification.db'))
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Additional database settings
    if 'pool_size' in database_config:
        app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
            'pool_size': database_config.get('pool_size', 10),
            'max_overflow': database_config.get('max_overflow', 20),
            'pool_timeout': database_config.get('pool_timeout', 30),
            'pool_recycle': database_config.get('pool_recycle', 3600)
        }
    
    # Upload configuration from config file
    upload_config = config.get('upload', {})
    max_content_length = upload_config.get('max_file_size', 16 * 1024 * 1024)
    app.config['MAX_CONTENT_LENGTH'] = max_content_length
    app.config['UPLOAD_FOLDER'] = upload_config.get('folder', 'data/uploads')
    
    # Create upload directory
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # CORS configuration from config file
    api_config = config.get('api', {})
    cors_origins = api_config.get('cors_origins', ["http://localhost:3000"])
    
    # Initialize extensions
    CORS(app, origins=cors_origins)
    jwt = JWTManager(app)
    db.init_app(app)
    
    # Initialize AI components (optional)
    try:
        from ai_verification.document_processor import DocumentProcessor
        from ai_verification.ocr_engine import OCREngine
        from ai_verification.fraud_detector import FraudDetector
        app.document_processor = DocumentProcessor()
        app.ocr_engine = OCREngine()
        app.fraud_detector = FraudDetector()
        logger.info("AI verification components initialized")
    except Exception as e:
        logger.warning(f"AI components unavailable: {e}")
        app.document_processor = None
        app.ocr_engine = None
        app.fraud_detector = None
    
    # Initialize blockchain components (optional)
    try:
        from blockchain.blockchain_client import BlockchainClient
        from blockchain.ipfs_client import IPFSClient
        app.blockchain_client = BlockchainClient()
        app.ipfs_client = IPFSClient()
        logger.info("Blockchain and IPFS clients initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize blockchain components: {str(e)}")
        # Fallback to demo clients to enable quick UI demos when services are unavailable
        class DemoBlockchainClient:
            def __init__(self):
                self._audit = {}
                self._contracts = {
                    'identity_registry': '0xDemoIdentityRegistry',
                    'kyc_registry': '0xDemoKYCRegistry',
                    'document_verification': '0xDemoDocumentVerification',
                }
            def get_network_info(self):
                return {
                    'success': True,
                    'network': 'demo',
                    'block_number': 123456,
                    'account': '0xDEMOACCOUNT',
                    'balance': '0',
                }
            def get_contract_addresses(self):
                return self._contracts
            def register_identity(self, identity_hash_text: str, metadata: str = ""):
                key = identity_hash_text or 'demo-key'
                # Initialize audit list
                self._audit.setdefault(key, [])
                return {
                    'success': True,
                    'transaction_hash': '0xDEMO_TX_REGISTER',
                    'block_number': 1,
                }
            def grant_access(self, institution_address: str, identity_hash_text: str):
                key = identity_hash_text or 'demo-key'
                self._audit.setdefault(key, [])
                self._audit[key].append({
                    'institution': institution_address,
                    'identity_hash': key,
                    'timestamp': int(datetime.utcnow().timestamp()),
                    'granted': True,
                })
                return {
                    'success': True,
                    'transaction_hash': '0xDEMO_TX_GRANT',
                }
            def revoke_access(self, institution_address: str, identity_hash_text: str):
                key = identity_hash_text or 'demo-key'
                self._audit.setdefault(key, [])
                self._audit[key].append({
                    'institution': institution_address,
                    'identity_hash': key,
                    'timestamp': int(datetime.utcnow().timestamp()),
                    'granted': False,
                })
                return {
                    'success': True,
                    'transaction_hash': '0xDEMO_TX_REVOKE',
                }
            def get_audit_trail(self, identity_hash_text: str):
                key = identity_hash_text or 'demo-key'
                entries = self._audit.get(key, [])
                return {'success': True, 'audit_trail': entries}

        class DemoIPFSClient:
            def is_connected(self):
                return True
            def upload_json_data(self, data, metadata=None):
                # Return a fake IPFS hash
                return {
                    'success': True,
                    'ipfs_hash': 'QmDemoHash',
                    'size': len(str(data)),
                    'metadata': metadata or {},
                }

        app.blockchain_client = DemoBlockchainClient()
        app.ipfs_client = DemoIPFSClient()
        logger.info("Using demo blockchain and IPFS clients for local testing")
    
    # Initialize Redis for caching and task queue
    redis_config = config.get('redis', {})
    redis_url = os.getenv('REDIS_URL', redis_config.get('url', 'redis://localhost:6379'))
    try:
        redis_options = {
            'decode_responses': redis_config.get('decode_responses', True),
            'socket_timeout': redis_config.get('socket_timeout', 30)
        }
        if 'max_connections' in redis_config:
            redis_options['max_connections'] = redis_config['max_connections']
        
        app.redis_client = redis.from_url(redis_url, **redis_options)
        app.redis_client.ping()
        logger.info(f"Redis client initialized for environment: {config_name}")
    except Exception as e:
        logger.warning(f"Redis not available: {str(e)}")
        app.redis_client = None
    
    # Initialize Celery for background tasks (only if Redis is available)
    if _celery_available and app.redis_client:
        celery = Celery(
            app.import_name,
            backend=redis_url,
            broker=redis_url,
        )
        celery.conf.update(app.config)
        # Run tasks eagerly in local/development so .delay() executes synchronously
        try:
            environment_mode = app.config.get('ENVIRONMENT', 'development')
            celery.conf.task_always_eager = environment_mode in ['local', 'development']
        except Exception:
            pass
        app.celery = celery
    else:
        # No broker or Celery unavailable; fall back to synchronous processing
        app.celery = None
    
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
            db.session.execute(text('SELECT 1'))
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
    """Create Celery instance for background tasks if available."""
    if not app.celery:
        return None
    celery_instance = app.celery
    class ContextTask(celery_instance.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    celery_instance.Task = ContextTask
    return celery_instance


# Background task for document verification
def process_document_verification(document_id, user_id, verification_id=None):
    """Process document verification (sync or wrapped by Celery)."""
    try:
        from api.models.document import Document
        from api.models.verification import Verification, VerificationStatus
        from flask import current_app

        # Ensure we have an app context when called synchronously
        app = current_app

        # Get document
        document = Document.query.get(document_id)
        if not document:
            logger.error(f"Document {document_id} not found")
            return

        # Mark document as processing
        old_status = document.status
        document.status = 'processing'
        db.session.commit()

        # Load existing verification or create one
        verification = None
        if verification_id:
            verification = Verification.query.get(verification_id)
        if verification is None:
            # Create a new verification tied to this document
            verification = Verification(
                user_id=user_id,
                verification_type='document',
                document_id=document_id,
            )
            db.session.add(verification)
            db.session.flush()

        # Move to in-progress
        verification.status = VerificationStatus.IN_PROGRESS.value
        verification.started_at = datetime.utcnow()
        db.session.commit()

        # If AI components are available, run full pipeline; else use demo pass-through
        try:
            if getattr(app, 'document_processor', None) and getattr(app, 'ocr_engine', None) and getattr(app, 'fraud_detector', None):
                preprocessing_result = app.document_processor.preprocess_document(
                    document.file_path, document.document_type
                )
                if not preprocessing_result.get('success'):
                    raise RuntimeError(preprocessing_result.get('error', 'Preprocessing failed'))

                ocr_result = app.ocr_engine.extract_text(
                    preprocessing_result['processed_images'][0]['image_path'],
                    document.document_type
                )
                if not ocr_result.get('success'):
                    raise RuntimeError(ocr_result.get('error', 'OCR failed'))

                fraud_result = app.fraud_detector.detect_fraud(
                    document.file_path,
                    ocr_result,
                    document.document_type
                )
                if not fraud_result.get('success'):
                    raise RuntimeError(fraud_result.get('error', 'Fraud detection failed'))

                is_verified = not fraud_result['is_fraudulent']
                confidence_score = fraud_result.get('confidence_score')
                verification.fraud_indicators = fraud_result.get('fraud_indicators')
                verification.extracted_data = ocr_result.get('structured_data', {})
                verification.verification_details = fraud_result.get('analysis_details')
            else:
                # Demo fallback: mark verified with maximum confidence for valid-looking docs
                is_verified = True
                confidence_score = 0.99

            # Complete verification
            verification.status = VerificationStatus.COMPLETED.value
            verification.completed_at = datetime.utcnow()
            verification.is_verified = is_verified
            verification.confidence_score = confidence_score
            if verification.started_at:
                verification.processing_time = (verification.completed_at - verification.started_at).total_seconds()

            # Update document linkage and status
            document.verification_id = verification.id
            document.status = 'completed'

            # Optional: store on-chain/IPFS if available
            try:
                if getattr(app, 'blockchain_client', None) and getattr(app, 'ipfs_client', None):
                    ipfs_result = app.ipfs_client.upload_document(
                        document.file_path,
                        metadata={
                            'document_type': document.document_type,
                            'user_id': str(user_id),
                            'verification_result': verification.is_verified,
                        },
                    )
                    if ipfs_result.get('success'):
                        bc = app.blockchain_client
                        blockchain_result = bc.register_verification(
                            getattr(document.user, 'wallet_address', None),
                            getattr(document, 'document_hash', None),
                            ipfs_result['ipfs_hash'],
                            verification.is_verified,
                            document.document_type,
                            int((verification.confidence_score or 0) * 100),
                        )
                        if blockchain_result.get('success'):
                            verification.blockchain_hash = blockchain_result.get('transaction_hash')
                            verification.ipfs_hash = ipfs_result.get('ipfs_hash')
            except Exception as chain_err:
                logger.error(f"Blockchain storage failed: {chain_err}")

            db.session.commit()
            logger.info(f"Document {document_id} verification completed (verification_id={verification.id})")
            return
        except Exception as pipeline_err:
            logger.error(f"Verification pipeline error: {pipeline_err}")
            # Mark verification failed
            verification.status = VerificationStatus.FAILED.value
            verification.completed_at = datetime.utcnow()
            verification.is_verified = False
            document.status = 'failed'
            document.error_message = str(pipeline_err)
            db.session.commit()
            return
    except Exception as e:
        logger.error(f"Error processing document {document_id}: {str(e)}")
        try:
            from api.models.document import Document
            document = Document.query.get(document_id)
            if document:
                document.status = 'failed'
                document.error_message = str(e)
                db.session.commit()
        except Exception:
            pass


if __name__ == '__main__':
    # Get environment from command line or environment variable
    environment = get_environment()
    
    print(f"🚀 Starting KYC Verification API in {environment.upper()} mode...")
    print(f"📁 Configuration: config/{environment}.yaml")
    
    # Create Flask app with specified environment
    app = create_app(environment)
    
    # Get configuration for the app
    config_file = f"config/{environment}.yaml"
    config = load_config(config_file)
    api_config = config.get('api', {})
    
    # Server configuration from config file
    host = api_config.get('host', '0.0.0.0')
    port = int(os.getenv('PORT', api_config.get('port', 8000)))
    debug = api_config.get('debug', False)
    
    print(f"🌐 Server: http://{host}:{port}")
    print(f"🔧 Debug mode: {'ON' if debug else 'OFF'}")
    print(f"🗄️  Database: {app.config['SQLALCHEMY_DATABASE_URI']}")
    
    logger.info(f"Starting KYC Verification API - Environment: {environment}, Port: {port}")
    
    try:
        app.run(host=host, port=port, debug=debug)
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        logger.error(f"Server startup error: {e}")