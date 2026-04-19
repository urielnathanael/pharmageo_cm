#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Script de test de connexion
# Fichier    : backend/test_login.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Test du endpoint /auth/login après correction
#              de l'erreur Pydantic ForwardRef
# ============================================================

import requests
import json
from datetime import datetime

# Configuration
BASE_URL = "http://127.0.0.1:8001"
LOGIN_URL = f"{BASE_URL}/auth/login"

# Credentials de test (admin créé dans seed_data.sql)
TEST_CREDENTIALS = {
    "email": "admin@pharmageo.cm",
    "password": "Test1234!"
}

def test_login():
    """Test de connexion avec les credentials admin."""
    print("=" * 70)
    print("🧪 TEST DE CONNEXION - PharmaGeo CM")
    print("=" * 70)
    print(f"📍 URL: {LOGIN_URL}")
    print(f"📧 Email: {TEST_CREDENTIALS['email']}")
    print(f"🔑 Password: {'*' * len(TEST_CREDENTIALS['password'])}")
    print("-" * 70)
    
    try:
        # Envoi de la requête POST
        print("⏳ Envoi de la requête...")
        response = requests.post(
            LOGIN_URL,
            json=TEST_CREDENTIALS,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        print(f"📊 Status Code: {response.status_code}")
        print("-" * 70)
        
        # Analyse de la réponse
        if response.status_code == 200:
            print("✅ SUCCÈS - Connexion réussie !")
            print("-" * 70)
            
            data = response.json()
            print("📦 Réponse JSON:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            
            # Vérification des tokens
            if "access_token" in data and "refresh_token" in data:
                print("-" * 70)
                print("✅ Tokens générés avec succès")
                print(f"🔐 Access Token: {data['access_token'][:50]}...")
                print(f"🔄 Refresh Token: {data['refresh_token'][:50]}...")
                print(f"👤 User: {data.get('user', {}).get('email')}")
                print(f"🎭 Role: {data.get('user', {}).get('role')}")
                print("-" * 70)
                print("🎉 TEST RÉUSSI - L'erreur Pydantic ForwardRef est RÉSOLUE !")
            else:
                print("⚠️  Tokens manquants dans la réponse")
                
        elif response.status_code == 401:
            print("❌ ÉCHEC - Credentials invalides")
            print(f"📄 Réponse: {response.text}")
            
        elif response.status_code == 500:
            print("❌ ÉCHEC - Erreur serveur (500)")
            print("🔍 L'erreur Pydantic ForwardRef persiste peut-être...")
            print(f"📄 Réponse: {response.text}")
            
        else:
            print(f"⚠️  Status inattendu: {response.status_code}")
            print(f"📄 Réponse: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ ERREUR - Impossible de se connecter au backend")
        print("💡 Vérifiez que le backend est démarré sur http://127.0.0.1:8001")
        print("   Commande: cd backend && uvicorn app.main:app --reload --port 8001")
        
    except requests.exceptions.Timeout:
        print("❌ ERREUR - Timeout de la requête (>10s)")
        
    except Exception as e:
        print(f"❌ ERREUR INATTENDUE: {type(e).__name__}")
        print(f"📄 Message: {str(e)}")
    
    print("=" * 70)

if __name__ == "__main__":
    test_login()
