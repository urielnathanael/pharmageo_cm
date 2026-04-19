#!/usr/bin/env python3
"""
Test script to verify the login endpoint returns the correct ApiResponse format.
"""
import requests
import json

BASE_URL = "http://localhost:8001"

def test_login():
    """Test login with correct credentials."""
    print("=" * 80)
    print("TEST: Login with admin@pharmageo.cm / Test1234!")
    print("=" * 80)
    
    response = requests.post(
        f"{BASE_URL}/auth/login",
        json={
            "email": "admin@pharmageo.cm",
            "password": "Test1234!"
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    print(f"\nResponse Body:")
    print(json.dumps(response.json(), indent=2))
    
    if response.status_code == 200:
        data = response.json()
        print("\n✅ VALIDATION:")
        print(f"  - Has 'success' field: {('success' in data)}")
        print(f"  - Has 'data' field: {('data' in data)}")
        print(f"  - Has 'message' field: {('message' in data)}")
        
        if 'data' in data:
            print(f"  - data has 'access_token': {('access_token' in data['data'])}")
            print(f"  - data has 'refresh_token': {('refresh_token' in data['data'])}")
            print(f"  - data has 'user': {('user' in data['data'])}")
            
            if 'user' in data['data']:
                user = data['data']['user']
                print(f"    - user.id: {user.get('id')}")
                print(f"    - user.email: {user.get('email')}")
                print(f"    - user.role: {user.get('role')}")
    else:
        print(f"\n❌ ERROR: Expected 200, got {response.status_code}")

if __name__ == "__main__":
    test_login()
