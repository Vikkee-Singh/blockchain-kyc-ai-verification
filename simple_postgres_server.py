"""
Simple PostgreSQL Authentication Server

This module provides a clean Flask server dedicated to PostgreSQL authentication
without conflicts from existing models.
"""

import os
import sys
import yaml
import logging
from pathlib import Path
from datetime import datetime, timedelta
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask extensions
db = SQLAlchemy()
jwt = JWTManager()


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
    app.config['JWT_SECRET_KEY'] = config.get('security', {}).get('jwt_secret_key', 'fallback-jwt-secret')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(
        seconds=config.get('security', {}).get('jwt_access_token_expires', 3600)
    )
    app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(
        seconds=config.get('security', {}).get('jwt_refresh_token_expires', 2592000)
    )
    
    # Set encryption key environment variable
    encryption_key = config.get('security', {}).get('encryption_key')
    if encryption_key:
        os.environ['ENCRYPTION_KEY'] = encryption_key
    elif 'ENCRYPTION_KEY' not in os.environ:
        # Generate temporary key for development
        try:
            from cryptography.fernet import Fernet
            temp_key = Fernet.generate_key().decode()
            os.environ['ENCRYPTION_KEY'] = temp_key
            logger.warning("Using temporary encryption key. Set ENCRYPTION_KEY in production!")
        except ImportError:
            logger.warning("Cryptography not available, encryption disabled")
    
    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    
    # CORS Configuration
    cors_origins = config.get('cors', {}).get('origins', ['http://localhost:3000'])
    CORS(app, origins=cors_origins, supports_credentials=True)
    
    # Import and register models after app initialization
    with app.app_context():
        try:
            from standalone_postgres_models import User, TokenBlacklist
            
            # Create tables
            db.create_all()
            logger.info("Database tables created successfully")
            
            # Token blacklist checker
            @jwt.token_in_blocklist_loader
            def check_if_token_revoked(jwt_header, jwt_payload):
                jti = jwt_payload['jti']
                return TokenBlacklist.is_token_revoked(jti)
                
        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            return None
    
    # Import and register authentication routes
    try:
        from standalone_auth_routes import auth_bp
        app.register_blueprint(auth_bp, url_prefix='/api/auth')
        logger.info("Authentication routes registered successfully")
    except Exception as e:
        logger.error(f"Failed to register auth routes: {e}")
    
    # Health check endpoint
    @app.route('/api/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'environment': environment,
            'postgres_available': True,
            'jwt_available': True,
            'timestamp': datetime.utcnow().isoformat()
        })
    
    # Root endpoint
    @app.route('/')
    def root():
        return jsonify({
            'message': 'KYC PostgreSQL Authentication API',
            'version': '1.0.0',
            'environment': environment,
            'endpoints': {
                'health': '/api/health',
                'auth': '/api/auth/',
                'register': '/api/auth/register',
                'login': '/api/auth/login',
                'profile': '/api/auth/profile'
            }
        })
    
    return app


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
    
    if not app:
        logger.error("Failed to create application")
        sys.exit(1)
    
    # Load configuration for server settings
    config = load_config(environment)
    server_config = config.get('server', {})
    
    # Server configuration
    host = server_config.get('host', '0.0.0.0')
    port = server_config.get('port', 5000)
    debug = server_config.get('debug', environment != 'production')
    
    # Log startup information
    logger.info(f"Starting PostgreSQL Authentication Server")
    logger.info(f"Environment: {environment}")
    logger.info(f"Host: {host}")
    logger.info(f"Port: {port}")
    logger.info(f"Debug: {debug}")
    
    print(f"""
╔═══════════════════════════════════════════════════════════════╗
║              KYC PostgreSQL Authentication API                ║
║                                                               ║
║  Environment: {environment:<14}                                ║
║  URL: http://{host}:{port}                                   ║
║  Health Check: http://{host}:{port}/api/health             ║
║  Auth Endpoints: http://{host}:{port}/api/auth/            ║
║                                                               ║
║  Authentication Endpoints:                                    ║
║  • POST /api/auth/register - Register new user               ║
║  • POST /api/auth/login - Login user                         ║
║  • GET /api/auth/profile - Get user profile (JWT required)   ║
║  • PUT /api/auth/profile - Update profile (JWT required)     ║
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