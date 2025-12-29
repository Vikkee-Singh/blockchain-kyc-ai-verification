#!/usr/bin/env python3
"""
Test script to verify API endpoints for different environments
"""

import requests
import sys
import time

def test_api(base_url, environment):
    """Test API endpoints for a given environment."""
    print(f"\n🧪 Testing {environment.upper()} environment")
    print(f"📍 Base URL: {base_url}")
    
    try:
        # Test health endpoint
        health_url = f"{base_url}/api/v1/health"
        print(f"Testing: {health_url}")
        
        response = requests.get(health_url, timeout=5)
        print(f"✅ Health check: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Response: {data}")
        
        # Test auth endpoints
        auth_url = f"{base_url}/api/v1/auth/login"
        print(f"Testing: {auth_url}")
        
        auth_response = requests.post(auth_url, 
                                    json={"email": "test@example.com", "password": "test"}, 
                                    timeout=5)
        print(f"✅ Auth test: {auth_response.status_code}")
        
        if auth_response.status_code == 200:
            auth_data = auth_response.json()
            print(f"   Response: {auth_data}")
            
        return True
        
    except requests.exceptions.ConnectionError:
        print(f"❌ Connection failed - server not running on {base_url}")
        return False
    except requests.exceptions.Timeout:
        print(f"❌ Timeout - server not responding on {base_url}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Main test function."""
    print("🚀 KYC Verification API Environment Test")
    
    # Test configurations
    environments = {
        "local": "http://localhost:3001",
        "development": "http://localhost:8000", 
        "production": "http://localhost:8000"  # Assuming same port for test
    }
    
    if len(sys.argv) > 1:
        # Test specific environment
        env = sys.argv[1].lower()
        if env in environments:
            test_api(environments[env], env)
        else:
            print(f"Unknown environment: {env}")
            print(f"Available: {', '.join(environments.keys())}")
    else:
        # Test all environments
        results = {}
        for env, url in environments.items():
            results[env] = test_api(url, env)
            time.sleep(1)  # Brief pause between tests
        
        print("\n📊 Test Summary:")
        for env, success in results.items():
            status = "✅ PASS" if success else "❌ FAIL"
            print(f"   {env}: {status}")

if __name__ == "__main__":
    main()