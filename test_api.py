#!/usr/bin/env python3
"""
Simple script to test the API
"""
import requests
import sys

try:
    response = requests.get('http://127.0.0.1:3001/api/v1/health', timeout=5)
    print(f"✅ API Status: {response.status_code}")
    print(f"✅ Response: {response.json()}")
    
    # Test auth endpoints
    auth_response = requests.post('http://127.0.0.1:3001/api/v1/auth/login', 
                                 json={"email": "test@example.com", "password": "test"}, 
                                 timeout=5)
    print(f"✅ Auth Status: {auth_response.status_code}")
    print(f"✅ Auth Response: {auth_response.json()}")
    
except Exception as e:
    print(f"❌ Error connecting to API: {e}")
    sys.exit(1)