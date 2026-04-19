#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Test de connexion pour tous les utilisateurs
# Fichier    : backend/test_all_users.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Teste la connexion pour tous les utilisateurs
# ============================================================

import requests
import json

# Configuration
BASE_URL = "http://127.0.0.1:8001"
LOGIN_URL = f"{BASE_URL}/auth/login"

# Liste des utilisateurs à tester
TEST_USERS = [
    {"email": "superadmin@pharmageo.cm", "password": "Test1234!", "role": "super_admin"},
    {"email": "admin@pharmageo.cm", "password": "Test1234!", "role": "admin"},
    {"email": "pharm.yaounde@pharmageo.cm", "password": "Test1234!", "role": "pharmacien"},
    {"email": "pharm.douala@pharmageo.cm", "password": "Test1234!", "role": "pharmacien"},
    {"email": "patient1@gmail.com", "password": "Test1234!", "role": "patient"},
]

def test_user_login(email, password, expected_role):
    """Test de connexion pour un utilisateur."""
    try:
        response = requests.post(
            LOGIN_URL,
            json={"email": email, "password": password},
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            user_role = data.get("user", {}).get("role")
            
            if user_role == expected_role:
                return "✅ SUCCÈS", data
            else:
                return f"⚠️  RÔLE INCORRECT (attendu: {expected_role}, reçu: {user_role})", data
        else:
            return f"❌ ÉCHEC ({response.status_code})", response.text
            
    except Exception as e:
        return f"❌ ERREUR", str(e)

def main():
    print("=" * 80)
    print("🧪 TEST DE CONNEXION - TOUS LES UTILISATEURS")
    print("=" * 80)
    print(f"📍 URL: {LOGIN_URL}")
    print(f"👥 Utilisateurs à tester: {len(TEST_USERS)}")
    print("=" * 80)
    
    success_count = 0
    fail_count = 0
    
    for i, user in enumerate(TEST_USERS, 1):
        print(f"\n{'─' * 80}")
        print(f"TEST #{i} - {user['role'].upper()}")
        print(f"{'─' * 80}")
        print(f"📧 Email: {user['email']}")
        print(f"🔑 Password: {'*' * len(user['password'])}")
        print(f"🎭 Rôle attendu: {user['role']}")
        print()
        
        status, result = test_user_login(user['email'], user['password'], user['role'])
        
        print(f"📊 Résultat: {status}")
        
        if "SUCCÈS" in status:
            success_count += 1
            if isinstance(result, dict):
                print(f"👤 User ID: {result.get('user', {}).get('id')}")
                print(f"📛 Nom: {result.get('user', {}).get('first_name')} {result.get('user', {}).get('last_name')}")
                print(f"🎭 Rôle: {result.get('user', {}).get('role')}")
                print(f"🔐 Token généré: ✅")
        else:
            fail_count += 1
            print(f"❌ Détails: {result}")
    
    print(f"\n{'=' * 80}")
    print("📊 RÉSUMÉ")
    print(f"{'=' * 80}")
    print(f"✅ Succès: {success_count}/{len(TEST_USERS)}")
    print(f"❌ Échecs: {fail_count}/{len(TEST_USERS)}")
    
    if success_count == len(TEST_USERS):
        print(f"\n🎉 TOUS LES TESTS SONT RÉUSSIS !")
    else:
        print(f"\n⚠️  Certains tests ont échoué")
    
    print(f"{'=' * 80}")

if __name__ == "__main__":
    main()
