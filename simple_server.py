#!/usr/bin/env python3
"""
Simple Flask server starter for KYC Verification API
"""

import os
import sys
import yaml
from flask import Flask, jsonify
from flask_cors import CORS

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

def get_environment():
    """Get environment from command line or environment variable."""
    if len(sys.argv) > 1:
        env_arg = sys.argv[1].lower()
        if env_arg in ['local', 'development', 'dev', 'production', 'prod']:
            if env_arg in ['local']:
                return 'local'
            elif env_arg in ['development', 'dev']:
                return 'development'
            elif env_arg in ['production', 'prod']:
                return 'production'
    
    env = os.getenv('FLASK_ENV', os.getenv('ENV', 'local')).lower()
    if env in ['production', 'prod']:
        return 'production'
    elif env in ['development', 'dev']:
        return 'development'
    else:
        return 'local'

def load_config(config_file):
    """Load configuration from YAML file."""
    try:
        with open(config_file, 'r') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print(f"⚠️  Configuration file {config_file} not found, using defaults")
        return {}

# Get environment and load configuration
environment = get_environment()
config_file = f"config/{environment}.yaml"
config = load_config(config_file)

app = Flask(__name__)

# Configure CORS based on environment
api_config = config.get('api', {})
cors_origins = api_config.get('cors_origins', ["http://localhost:3000"])
CORS(app, origins=cors_origins)

@app.route('/')
def health_check():
    return jsonify({
        "status": "success",
        "message": "KYC Verification API is running",
        "version": "1.0.0"
    })

@app.route('/api/health')
def api_health():
    return jsonify({
        "status": "healthy",
        "service": "KYC Verification API",
        "timestamp": "2025-10-18"
    })

@app.route('/api/v1/health')
def api_v1_health():
    return jsonify({
        "status": "healthy",
        "service": "KYC Verification API v1",
        "timestamp": "2025-10-21"
    })

@app.route('/api/auth/register', methods=['POST'])
def register():
    return jsonify({
        "status": "success", 
        "message": "Registration endpoint - Backend running successfully!",
        "note": "Full API implementation would handle user registration here"
    })

@app.route('/api/v1/auth/register', methods=['POST'])
def register_v1():
    return jsonify({
        "status": "success", 
        "message": "Registration endpoint - Backend running successfully!",
        "note": "Full API implementation would handle user registration here",
        "user": {
            "id": 1,
            "email": "test@example.com",
            "firstName": "Test",
            "lastName": "User"
        },
        "token": "mock-jwt-token"
    })

@app.route('/api/auth/login', methods=['POST'])
def login():
    return jsonify({
        "status": "success",
        "message": "Login endpoint - Backend running successfully!",
        "note": "Full API implementation would handle user authentication here"
    })

@app.route('/api/v1/auth/login', methods=['POST'])
def login_v1():
    return jsonify({
        "status": "success",
        "message": "Login endpoint - Backend running successfully!",
        "note": "Full API implementation would handle user authentication here",
        "user": {
            "id": 1,
            "email": "test@example.com",
            "firstName": "Test",
            "lastName": "User"
        },
        "token": "mock-jwt-token"
    })

if __name__ == '__main__':
    # Get server configuration from config file
    api_config = config.get('api', {})
    host = api_config.get('host', '127.0.0.1')
    port = int(os.getenv('PORT', api_config.get('port', 3001)))
    debug = api_config.get('debug', False)
    
    print(f"🚀 Starting KYC Verification API server...")
    print(f"� Environment: {environment.upper()}")
    print(f"📁 Config file: {config_file}")
    print(f"📍 Server: http://{host}:{port}")
    print(f"� Debug mode: {'ON' if debug else 'OFF'}")
    print(f"�🔗 CORS origins: {cors_origins}")
    print("🔗 Frontend proxy should connect successfully now")
    
    try:
        app.run(host=host, port=port, debug=debug)
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting server: {e}")