"""
Enhanced Flask Server for KYC Verification with PostgreSQL Authentication

This module provides an enhanced Flask server that supports environment-based
configuration and PostgreSQL authentication with encrypted sensitive data storage.
"""

import os
import sys
import yaml
import logging
from pathlib import Path
from datetime import datetime, timedelta
from flask import Flask, jsonify
from flask_cors import CORS
import secrets

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(environment='local'):
    """Load configuration based on environment."""
    config_file = f'config/{environment}.yaml'
    
    if not os.path.exists(config_file):
        logger.warning(f"Config file {config_file} not found. Using local.yaml")
        config_file = 'config/local.yaml'
    
    try:
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)
        logger.info(f"Loaded configuration from {config_file}")
        return config
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return {}


def create_app(environment='local'):
    """Create and configure Flask application."""
    app = Flask(__name__)
    
    # Load configuration
    config = load_config(environment)
    
    # Configure Flask
    app.config['SECRET_KEY'] = config.get('security', {}).get('secret_key', 'fallback-secret-key')
    app.config['SQLALCHEMY_DATABASE_URI'] = config.get('database', {}).get('url', 'sqlite:///fallback.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_size': config.get('database', {}).get('pool_size', 5),
        'max_overflow': config.get('database', {}).get('max_overflow', 10),
        'pool_timeout': config.get('database', {}).get('pool_timeout', 30),
    }
    
    # JWT Configuration
    try:
        from flask_jwt_extended import JWTManager
        
        app.config['JWT_SECRET_KEY'] = config.get('security', {}).get('jwt_secret_key', 'fallback-jwt-secret')
        app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(
            seconds=config.get('security', {}).get('jwt_access_token_expires', 3600)
        )
        app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(
            seconds=config.get('security', {}).get('jwt_refresh_token_expires', 2592000)
        )
        
        jwt = JWTManager(app)
        JWT_AVAILABLE = True
        logger.info("JWT Manager initialized successfully")
        
        # Token blacklist checker
        @jwt.token_in_blocklist_loader
        def check_if_token_revoked(jwt_header, jwt_payload):
            try:
                from api.routes.postgres_auth_routes import check_if_token_revoked
                return check_if_token_revoked(jwt_header, jwt_payload)
            except ImportError:
                return False
                
    except ImportError:
        JWT_AVAILABLE = False
        logger.warning("Flask-JWT-Extended not available")
    
    # Set encryption key environment variable
    encryption_key = config.get('security', {}).get('encryption_key')
    if encryption_key:
        os.environ['ENCRYPTION_KEY'] = encryption_key
    elif 'ENCRYPTION_KEY' not in os.environ:
        # Generate temporary key for development
        from cryptography.fernet import Fernet
        temp_key = Fernet.generate_key().decode()
        os.environ['ENCRYPTION_KEY'] = temp_key
        logger.warning("Using temporary encryption key. Set ENCRYPTION_KEY in production!")
    
    # CORS Configuration
    cors_origins = config.get('cors', {}).get('origins', ['http://localhost:3000'])
    CORS(app, origins=cors_origins, supports_credentials=True)
    
    # Initialize Database
    try:
        from api.models.database import db, init_db
        
        # Try PostgreSQL first, fallback to SQLite
        try:
            init_db(app)
            db.create_all()
            POSTGRES_AVAILABLE = True
            logger.info("PostgreSQL database initialized successfully")
        except Exception as e:
            logger.warning(f"PostgreSQL connection failed: {e}")
            
            # Try fallback URL if available
            fallback_url = config.get('database', {}).get('fallback_url')
            if fallback_url:
                app.config['SQLALCHEMY_DATABASE_URI'] = fallback_url
                try:
                    init_db(app)
                    db.create_all()
                    POSTGRES_AVAILABLE = False
                    logger.info("Fallback SQLite database initialized successfully")
                except Exception as e2:
                    logger.error(f"Database initialization failed completely: {e2}")
                    POSTGRES_AVAILABLE = False
            else:
                POSTGRES_AVAILABLE = False
                
    except ImportError:
        POSTGRES_AVAILABLE = False
        logger.warning("Database models not available")
    
    # Register PostgreSQL Authentication Routes
    try:
        from api.routes.postgres_auth_routes import postgres_auth_bp
        app.register_blueprint(postgres_auth_bp, url_prefix='/api/auth')
        logger.info("PostgreSQL authentication routes registered")
    except ImportError:
        logger.warning("PostgreSQL authentication routes not available")
    
    # Register fallback routes if PostgreSQL is not available
    if not POSTGRES_AVAILABLE:
        register_fallback_routes(app)
    
    # Health check endpoint
    @app.route('/api/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'environment': environment,
            'postgres_available': POSTGRES_AVAILABLE,
            'jwt_available': JWT_AVAILABLE if 'JWT_AVAILABLE' in locals() else False,
            'timestamp': datetime.utcnow().isoformat()
        })
    
    # Root endpoint
    @app.route('/')
    def root():
        return jsonify({
            'message': 'KYC Verification API Server',
            'version': '1.0.0',
            'environment': environment,
            'endpoints': {
                'health': '/api/health',
                'auth': '/api/auth/',
                'docs': '/api/docs' if environment != 'production' else None
            }
        })
    
    return app


def register_fallback_routes(app):
    """Register fallback authentication routes when PostgreSQL is not available."""
    logger.info("Registering fallback authentication routes")
    
    @app.route('/api/auth/register', methods=['POST'])
    def fallback_register():
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available. Please install PostgreSQL and required dependencies.'
            }
        }), 503
    
    @app.route('/api/auth/login', methods=['POST'])
    def fallback_login():
        return jsonify({
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'PostgreSQL authentication service is not available. Please install PostgreSQL and required dependencies.'
            }
        }), 503
    
    @app.route('/api/auth/health', methods=['GET'])
    def fallback_auth_health():
        return jsonify({
            'status': 'unavailable',
            'message': 'PostgreSQL authentication service is not available',
            'postgres_available': False
        }), 503


def get_environment_from_args():
    """Get environment from command line arguments."""
    if len(sys.argv) > 1:
        env = sys.argv[1].lower()
        if env in ['local', 'development', 'production']:
            return env
    return 'local'


if __name__ == '__main__':
    # Get environment from command line argument
    environment = get_environment_from_args()
    
    # Create Flask app
    app = create_app(environment)
    
    # Load configuration for server settings
    config = load_config(environment)
    server_config = config.get('server', {})
    
    # Server configuration
    host = server_config.get('host', '0.0.0.0')
    port = server_config.get('port', 5000)
    debug = server_config.get('debug', environment != 'production')
    
    # Log startup information
    logger.info(f"Starting KYC Verification API Server")
    logger.info(f"Environment: {environment}")
    logger.info(f"Host: {host}")
    logger.info(f"Port: {port}")
    logger.info(f"Debug: {debug}")
    
    print(f"""
╔═══════════════════════════════════════════════════════════════╗
║                    KYC Verification API Server               ║
║                                                               ║
║  Environment: {environment:<14}                                ║
║  URL: http://{host}:{port}                                   ║
║  Health Check: http://{host}:{port}/api/health             ║
║  Auth Endpoints: http://{host}:{port}/api/auth/            ║
║                                                               ║
║  Usage Examples:                                              ║
║  • POST /api/auth/register - Register new user               ║
║  • POST /api/auth/login - Login user                         ║
║  • GET /api/auth/profile - Get user profile (JWT required)   ║
║  • POST /api/auth/logout - Logout user (JWT required)        ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # Run the server
    try:
        app.run(host=host, port=port, debug=debug)
    except KeyboardInterrupt:
        logger.info("Server shutdown requested by user")
    except Exception as e:
        logger.error(f"Server error: {e}")