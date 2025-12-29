#!/usr/bin/env python3
"""
Test script for PostgreSQL authentication system.

This script tests the authentication endpoints to ensure everything is working correctly.
"""

import requests
import json
import sys
import time
from typing import Optional


class APITester:
    """Test class for API authentication endpoints."""
    
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url.rstrip('/')
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.session = requests.Session()
        
    def _make_request(self, method: str, endpoint: str, data: dict = None, headers: dict = None):
        """Make HTTP request to API."""
        url = f"{self.base_url}{endpoint}"
        req_headers = {'Content-Type': 'application/json'}
        
        if headers:
            req_headers.update(headers)
            
        if self.access_token and 'Authorization' not in req_headers:
            req_headers['Authorization'] = f'Bearer {self.access_token}'
        
        try:
            if method == 'GET':
                response = self.session.get(url, headers=req_headers)
            elif method == 'POST':
                response = self.session.post(url, json=data, headers=req_headers)
            elif method == 'PUT':
                response = self.session.put(url, json=data, headers=req_headers)
            else:
                raise ValueError(f"Unsupported method: {method}")
                
            return response
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
            return None
    
    def test_health_check(self):
        """Test health check endpoint."""
        print("🔍 Testing health check endpoint...")
        
        response = self._make_request('GET', '/api/health')
        if response and response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed")
            print(f"   Status: {data.get('status')}")
            print(f"   PostgreSQL Available: {data.get('postgres_available')}")
            print(f"   JWT Available: {data.get('jwt_available')}")
            return True
        else:
            print("❌ Health check failed")
            if response:
                print(f"   Status Code: {response.status_code}")
                print(f"   Response: {response.text}")
            return False
    
    def test_register(self, user_data: dict):
        """Test user registration."""
        print(f"🔍 Testing user registration for {user_data['email']}...")
        
        response = self._make_request('POST', '/api/auth/register', user_data)
        
        if response and response.status_code == 201:
            data = response.json()
            self.access_token = data.get('access_token')
            self.refresh_token = data.get('refresh_token')
            print(f"✅ Registration successful")
            print(f"   User ID: {data['user']['id']}")
            print(f"   Email: {data['user']['email']}")
            print(f"   Token received: {'Yes' if self.access_token else 'No'}")
            return True
        else:
            print("❌ Registration failed")
            if response:
                print(f"   Status Code: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data.get('error', {}).get('message', 'Unknown error')}")
                except:
                    print(f"   Response: {response.text}")
            return False
    
    def test_login(self, email: str, password: str):
        """Test user login."""
        print(f"🔍 Testing login for {email}...")
        
        login_data = {'email': email, 'password': password}
        response = self._make_request('POST', '/api/auth/login', login_data)
        
        if response and response.status_code == 200:
            data = response.json()
            self.access_token = data.get('access_token')
            self.refresh_token = data.get('refresh_token')
            print(f"✅ Login successful")
            print(f"   User: {data['user']['first_name']} {data['user']['last_name']}")
            print(f"   KYC Status: {data['user']['kyc_status']}")
            print(f"   Token received: {'Yes' if self.access_token else 'No'}")
            return True
        else:
            print("❌ Login failed")
            if response:
                print(f"   Status Code: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data.get('error', {}).get('message', 'Unknown error')}")
                except:
                    print(f"   Response: {response.text}")
            return False
    
    def test_profile(self):
        """Test get user profile."""
        print("🔍 Testing get user profile...")
        
        if not self.access_token:
            print("❌ No access token available")
            return False
        
        response = self._make_request('GET', '/api/auth/profile')
        
        if response and response.status_code == 200:
            data = response.json()
            user = data['user']
            print(f"✅ Profile fetch successful")
            print(f"   Name: {user.get('first_name')} {user.get('last_name')}")
            print(f"   Email: {user.get('email')}")
            print(f"   Phone: {user.get('phone_number', 'Not set')}")
            print(f"   Address: {user.get('address_line1', 'Not set')}")
            return True
        else:
            print("❌ Profile fetch failed")
            if response:
                print(f"   Status Code: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data.get('error', {}).get('message', 'Unknown error')}")
                except:
                    print(f"   Response: {response.text}")
            return False
    
    def test_update_profile(self, update_data: dict):
        """Test update user profile."""
        print("🔍 Testing profile update...")
        
        if not self.access_token:
            print("❌ No access token available")
            return False
        
        response = self._make_request('PUT', '/api/auth/profile', update_data)
        
        if response and response.status_code == 200:
            data = response.json()
            print(f"✅ Profile update successful")
            print(f"   Updated fields: {', '.join(update_data.keys())}")
            return True
        else:
            print("❌ Profile update failed")
            if response:
                print(f"   Status Code: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data.get('error', {}).get('message', 'Unknown error')}")
                except:
                    print(f"   Response: {response.text}")
            return False
    
    def test_change_password(self, current_password: str, new_password: str):
        """Test password change."""
        print("🔍 Testing password change...")
        
        if not self.access_token:
            print("❌ No access token available")
            return False
        
        change_data = {
            'current_password': current_password,
            'new_password': new_password
        }
        response = self._make_request('POST', '/api/auth/change-password', change_data)
        
        if response and response.status_code == 200:
            print(f"✅ Password change successful")
            return True
        else:
            print("❌ Password change failed")
            if response:
                print(f"   Status Code: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data.get('error', {}).get('message', 'Unknown error')}")
                except:
                    print(f"   Response: {response.text}")
            return False
    
    def test_logout(self):
        """Test user logout."""
        print("🔍 Testing logout...")
        
        if not self.access_token:
            print("❌ No access token available")
            return False
        
        response = self._make_request('POST', '/api/auth/logout')
        
        if response and response.status_code == 200:
            print(f"✅ Logout successful")
            self.access_token = None
            self.refresh_token = None
            return True
        else:
            print("❌ Logout failed")
            if response:
                print(f"   Status Code: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data.get('error', {}).get('message', 'Unknown error')}")
                except:
                    print(f"   Response: {response.text}")
            return False


def main():
    """Run authentication tests."""
    print("╔═══════════════════════════════════════════════════════════════╗")
    print("║                PostgreSQL Authentication Test                 ║")
    print("║                                                               ║")
    print("║  This script tests the PostgreSQL authentication system      ║")
    print("║  Make sure the server is running before executing this test  ║")
    print("║                                                               ║")
    print("╚═══════════════════════════════════════════════════════════════╝")
    print()
    
    # Initialize tester
    base_url = "http://localhost:5000"
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
    
    tester = APITester(base_url)
    
    # Test data
    test_user = {
        'email': 'test@example.com',
        'password': 'SecurePassword123!',
        'first_name': 'John',
        'last_name': 'Doe',
        'phone_number': '+1234567890',
        'date_of_birth': '1990-01-01',
        'address_line1': '123 Main St',
        'city': 'New York',
        'state': 'NY',
        'country': 'USA',
        'postal_code': '12345'
    }
    
    update_data = {
        'phone_number': '+9876543210',
        'address_line2': 'Apt 4B'
    }
    
    # Run tests
    tests_passed = 0
    total_tests = 7
    
    print("Starting authentication tests...\n")
    
    # Test 1: Health check
    if tester.test_health_check():
        tests_passed += 1
    print()
    
    # Test 2: User registration
    if tester.test_register(test_user):
        tests_passed += 1
    print()
    
    # Test 3: Get profile
    if tester.test_profile():
        tests_passed += 1
    print()
    
    # Test 4: Update profile
    if tester.test_update_profile(update_data):
        tests_passed += 1
    print()
    
    # Test 5: Change password
    new_password = 'NewSecurePassword456!'
    if tester.test_change_password(test_user['password'], new_password):
        tests_passed += 1
    print()
    
    # Test 6: Logout
    if tester.test_logout():
        tests_passed += 1
    print()
    
    # Test 7: Login with new password
    if tester.test_login(test_user['email'], new_password):
        tests_passed += 1
    print()
    
    # Final logout
    tester.test_logout()
    
    # Results
    print("═" * 63)
    print(f"Test Results: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! PostgreSQL authentication system is working correctly.")
        return 0
    else:
        print("❌ Some tests failed. Check the server logs and configuration.")
        return 1


if __name__ == "__main__":
    sys.exit(main())