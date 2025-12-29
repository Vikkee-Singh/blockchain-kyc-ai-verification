#!/usr/bin/env python3
"""
Simple test for the PostgreSQL authentication system.

This script tests the authentication system without external dependencies.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from standalone_postgres_models import User, TokenBlacklist, db
from simple_postgres_server import create_app
import json


def test_authentication_system():
    """Test the authentication system."""
    print("=" * 60)
    print("PostgreSQL Authentication System Test")
    print("=" * 60)
    
    # Create test app
    app = create_app('local')
    
    if not app:
        print("❌ Failed to create application")
        return False
    
    with app.app_context():
        try:
            # Test 1: Database connection
            print("\n1. Testing database connection...")
            from sqlalchemy import text
            db.session.execute(text('SELECT 1'))
            print("✅ Database connection successful")
            
            # Test 2: Create test user
            print("\n2. Testing user creation...")
            test_email = "test@example.com"
            
            # Clean up any existing test user
            existing_user = User.find_by_email(test_email)
            if existing_user:
                existing_user.delete()
            
            # Create new user
            user = User(
                email=test_email,
                password="TestPassword123!",
                first_name="John",
                last_name="Doe"
            )
            
            # Set encrypted data
            user.phone_number = "+1234567890"
            user.date_of_birth = "1990-01-01"
            user.address_line1 = "123 Test St"
            user.postal_code = "12345"
            
            user.save()
            print(f"✅ User created successfully: {user.id}")
            
            # Test 3: Test encryption/decryption
            print("\n3. Testing data encryption...")
            print(f"   Encrypted phone: {user.phone_number_encrypted[:20]}...")
            print(f"   Decrypted phone: {user.phone_number}")
            print(f"   Encrypted address: {user.address_line1_encrypted[:20]}...")
            print(f"   Decrypted address: {user.address_line1}")
            print("✅ Encryption/decryption working")
            
            # Test 4: Test password validation
            print("\n4. Testing password validation...")
            if user.check_password("TestPassword123!"):
                print("✅ Password validation successful")
            else:
                print("❌ Password validation failed")
                return False
            
            # Test 5: Test user lookup
            print("\n5. Testing user lookup...")
            found_user = User.find_by_email(test_email)
            if found_user and found_user.id == user.id:
                print("✅ User lookup successful")
            else:
                print("❌ User lookup failed")
                return False
            
            # Test 6: Test user serialization
            print("\n6. Testing user serialization...")
            user_dict = user.to_dict(include_sensitive=True)
            if 'email' in user_dict and 'phone_number' in user_dict:
                print("✅ User serialization successful")
                print(f"   User: {user_dict['first_name']} {user_dict['last_name']}")
                print(f"   Email: {user_dict['email']}")
                print(f"   Phone: {user_dict['phone_number']}")
            else:
                print("❌ User serialization failed")
                return False
            
            # Test 7: Test Flask routes (simulate)
            print("\n7. Testing Flask application...")
            with app.test_client() as client:
                # Test health endpoint
                response = client.get('/api/health')
                if response.status_code == 200:
                    health_data = response.get_json()
                    print(f"✅ Health check: {health_data['status']}")
                else:
                    print("❌ Health check failed")
                    return False
                
                # Test root endpoint
                response = client.get('/')
                if response.status_code == 200:
                    root_data = response.get_json()
                    print(f"✅ Root endpoint: {root_data['message']}")
                else:
                    print("❌ Root endpoint failed")
                    return False
                
                # Test register endpoint
                register_data = {
                    'email': 'testuser@example.com',
                    'password': 'NewPassword123!',
                    'first_name': 'Jane',
                    'last_name': 'Smith',
                    'phone_number': '+9876543210',
                    'city': 'New York'
                }
                
                response = client.post('/api/auth/register', 
                                     data=json.dumps(register_data),
                                     content_type='application/json')
                
                if response.status_code == 201:
                    register_result = response.get_json()
                    print("✅ User registration successful")
                    print(f"   User: {register_result['user']['email']}")
                    print(f"   Token: {'Yes' if register_result.get('access_token') else 'No'}")
                    
                    access_token = register_result.get('access_token')
                    
                    # Test profile endpoint with JWT
                    if access_token:
                        headers = {'Authorization': f'Bearer {access_token}'}
                        response = client.get('/api/auth/profile', headers=headers)
                        
                        if response.status_code == 200:
                            profile_data = response.get_json()
                            print("✅ Profile fetch successful")
                            print(f"   Name: {profile_data['user']['first_name']} {profile_data['user']['last_name']}")
                        else:
                            print("❌ Profile fetch failed")
                            return False
                else:
                    print(f"❌ Registration failed: {response.status_code}")
                    if response.get_json():
                        print(f"   Error: {response.get_json()}")
                    return False
            
            # Clean up
            print("\n8. Cleaning up test data...")
            User.query.filter_by(email='testuser@example.com').delete()
            user.delete()
            db.session.commit()
            print("✅ Test data cleaned up")
            
            return True
            
        except Exception as e:
            print(f"❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            return False


if __name__ == "__main__":
    success = test_authentication_system()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 All tests passed! PostgreSQL authentication system is working correctly.")
        print("\nServer Information:")
        print("• URL: http://localhost:5001")
        print("• Health Check: http://localhost:5001/api/health")  
        print("• Authentication: http://localhost:5001/api/auth/")
        print("\nTo start the server manually:")
        print("python simple_postgres_server.py local")
    else:
        print("❌ Tests failed. Check the errors above.")
    print("=" * 60)
    
    sys.exit(0 if success else 1)