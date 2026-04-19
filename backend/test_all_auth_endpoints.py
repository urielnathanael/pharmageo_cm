#!/usr/bin/env python3
"""
Comprehensive test for all auth endpoints to verify ApiResponse format.
"""
import requests
import json
import time

BASE_URL = "http://localhost:8001"

def print_section(title):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)

def test_login():
    """Test login endpoint."""
    print_section("TEST 1: Login Endpoint")
    
    response = requests.post(
        f"{BASE_URL}/auth/login",
        json={
            "email": "admin@pharmageo.cm",
            "password": "Test1234!"
        }
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    # Validate response structure
    assert data.get("success") == True, "Missing or false 'success' field"
    assert "data" in data, "Missing 'data' field"
    assert "message" in data, "Missing 'message' field"
    assert "access_token" in data["data"], "Missing 'access_token' in data"
    assert "refresh_token" in data["data"], "Missing 'refresh_token' in data"
    assert "user" in data["data"], "Missing 'user' in data"
    
    print("✅ Response structure is correct")
    print(f"   - User: {data['data']['user']['email']} ({data['data']['user']['role']})")
    print(f"   - Message: {data['message']}")
    
    return data["data"]["access_token"], data["data"]["refresh_token"]

def test_refresh_token(refresh_token):
    """Test refresh token endpoint."""
    print_section("TEST 2: Refresh Token Endpoint")
    
    response = requests.post(
        f"{BASE_URL}/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    # Validate response structure
    assert data.get("success") == True, "Missing or false 'success' field"
    assert "data" in data, "Missing 'data' field"
    assert "message" in data, "Missing 'message' field"
    assert "access_token" in data["data"], "Missing 'access_token' in data"
    
    print("✅ Response structure is correct")
    print(f"   - New access token generated")
    print(f"   - Message: {data['message']}")
    
    return data["data"]["access_token"]

def test_logout(access_token, refresh_token):
    """Test logout endpoint."""
    print_section("TEST 3: Logout Endpoint")
    
    response = requests.post(
        f"{BASE_URL}/auth/logout",
        json={"refresh_token": refresh_token},
        headers={"Authorization": f"Bearer {access_token}"}
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    # Validate response structure
    assert data.get("success") == True, "Missing or false 'success' field"
    assert "data" in data, "Missing 'data' field"
    assert "message" in data, "Missing 'message' field"
    
    print("✅ Response structure is correct")
    print(f"   - Message: {data['message']}")

def test_register():
    """Test register endpoint."""
    print_section("TEST 4: Register Endpoint")
    
    # Generate unique email
    timestamp = int(time.time())
    email = f"testuser{timestamp}@gmail.com"
    
    response = requests.post(
        f"{BASE_URL}/auth/register",
        json={
            "email": email,
            "password": "Test1234!",
            "first_name": "Test",
            "last_name": "User",
            "phone": "+237123456789",
            "accepted_terms": True
        }
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    # Validate response structure
    assert data.get("success") == True, "Missing or false 'success' field"
    assert "data" in data, "Missing 'data' field"
    assert "message" in data, "Missing 'message' field"
    assert "user" in data["data"], "Missing 'user' in data"
    
    print("✅ Response structure is correct")
    print(f"   - User created: {data['data']['user']['email']}")
    print(f"   - Role: {data['data']['user']['role']}")
    print(f"   - Message: {data['message']}")

def test_forgot_password():
    """Test forgot password endpoint."""
    print_section("TEST 5: Forgot Password Endpoint")
    
    response = requests.post(
        f"{BASE_URL}/auth/forgot-password",
        json={"email": "admin@pharmageo.cm"}
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    # Validate response structure
    assert data.get("success") == True, "Missing or false 'success' field"
    assert "data" in data, "Missing 'data' field"
    assert "message" in data, "Missing 'message' field"
    
    print("✅ Response structure is correct")
    print(f"   - Message: {data['message']}")

def main():
    print("\n" + "🧪 COMPREHENSIVE AUTH ENDPOINTS TEST" + "\n")
    
    try:
        # Test login
        access_token, refresh_token = test_login()
        
        # Test refresh token
        new_access_token = test_refresh_token(refresh_token)
        
        # Test logout
        test_logout(new_access_token, refresh_token)
        
        # Test register
        test_register()
        
        # Test forgot password
        test_forgot_password()
        
        print_section("✅ ALL TESTS PASSED!")
        print("\nAll auth endpoints now return the correct ApiResponse format:")
        print("  - success: boolean")
        print("  - data: object (contains tokens, user, etc.)")
        print("  - message: string")
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
