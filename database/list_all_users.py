#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Liste tous les utilisateurs
# Fichier    : database/list_all_users.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Liste tous les utilisateurs avec leurs credentials
# ============================================================

import pymysql
from passlib.context import CryptContext

# Configuration MySQL (XAMPP)
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '',
    'database': 'pharmageo_cm',
    'charset': 'utf8mb4'
}

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

def list_users():
    """Liste tous les utilisateurs."""
    print("=" * 80)
    print("👥 LISTE DES UTILISATEURS - PharmaGeo CM")
    print("=" * 80)
    
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        # Récupérer tous les utilisateurs
        cursor.execute("""
            SELECT 
                id, email, first_name, last_name, role, 
                is_active, is_verified, is_blacklisted,
                password_hash, created_at
            FROM users
            WHERE deleted_at IS NULL
            ORDER BY id
        """)
        
        users = cursor.fetchall()
        
        if not users:
            print("❌ Aucun utilisateur trouvé")
            return
        
        print(f"\n📊 Total : {len(users)} utilisateur(s)\n")
        
        test_password = "Test1234!"
        
        for i, user in enumerate(users, 1):
            print(f"{'─' * 80}")
            print(f"👤 UTILISATEUR #{i}")
            print(f"{'─' * 80}")
            print(f"   ID           : {user['id']}")
            print(f"   Email        : {user['email']}")
            print(f"   Nom          : {user['first_name']} {user['last_name']}")
            print(f"   Rôle         : {user['role']}")
            print(f"   Actif        : {'✅ Oui' if user['is_active'] else '❌ Non'}")
            print(f"   Vérifié      : {'✅ Oui' if user['is_verified'] else '❌ Non'}")
            print(f"   Blacklisté   : {'⚠️  Oui' if user['is_blacklisted'] else '✅ Non'}")
            print(f"   Créé le      : {user['created_at']}")
            
            # Tester le mot de passe
            password_hash = user['password_hash']
            is_valid = pwd_ctx.verify(test_password, password_hash)
            
            print(f"\n   🔑 Test mot de passe '{test_password}' : ", end="")
            if is_valid:
                print(f"✅ VALIDE")
                print(f"\n   📋 CREDENTIALS DE CONNEXION :")
                print(f"      Email    : {user['email']}")
                print(f"      Password : {test_password}")
            else:
                print(f"❌ INVALIDE")
                print(f"      Hash : {password_hash[:50]}...")
        
        print(f"\n{'=' * 80}")
        print("📝 RÉSUMÉ")
        print(f"{'=' * 80}")
        
        # Compter par rôle
        cursor.execute("""
            SELECT role, COUNT(*) as count
            FROM users
            WHERE deleted_at IS NULL
            GROUP BY role
        """)
        
        roles = cursor.fetchall()
        print("\n👥 Utilisateurs par rôle :")
        for role in roles:
            print(f"   - {role['role']}: {role['count']}")
        
        # Compter actifs/inactifs
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) as actifs,
                SUM(CASE WHEN is_active = 0 THEN 1 ELSE 0 END) as inactifs
            FROM users
            WHERE deleted_at IS NULL
        """)
        
        status = cursor.fetchone()
        print(f"\n📊 Statut :")
        print(f"   - Actifs   : {status['actifs']}")
        print(f"   - Inactifs : {status['inactifs']}")
        
        cursor.close()
        conn.close()
        
        print(f"\n{'=' * 80}")
        
    except Exception as e:
        print(f"\n❌ ERREUR : {type(e).__name__}")
        print(f"Message : {str(e)}")

if __name__ == "__main__":
    list_users()
