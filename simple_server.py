#!/usr/bin/env python3
"""
Simple Flask server starter for KYC Verification API
"""

import os
import sys
from flask import Flask, jsonify
from flask_cors import CORS

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

app = Flask(__name__)
CORS(app)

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

@app.route('/api/auth/register', methods=['POST'])
def register():
    return jsonify({
        "status": "success", 
        "message": "Registration endpoint - Backend running successfully!",
        "note": "Full API implementation would handle user registration here"
    })

@app.route('/api/auth/login', methods=['POST'])
def login():
    return jsonify({
        "status": "success",
        "message": "Login endpoint - Backend running successfully!",
        "note": "Full API implementation would handle user authentication here"
    })

if __name__ == '__main__':
    print("🚀 Starting KYC Verification API server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("🔗 Frontend proxy should connect successfully now")
    app.run(host='0.0.0.0', port=8000, debug=True)