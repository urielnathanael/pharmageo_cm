#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Vérification utilisateur admin
# Fichier    : database/check_admin_user.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Vérifie l'existence et le mot de passe de l'admin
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

def check_admin():
    """Vérifie l'utilisateur admin."""
    print("=" * 70)
    print("🔍 VÉRIFICATION UTILISATEUR ADMIN")
    print("=" * 70)
    
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        # Rechercher l'admin
        cursor.execute("""
            SELECT 
                id, email, first_name, last_name, role, 
                is_active, is_verified, password_hash,
                created_at
            FROM users
            WHERE email = 'admin@pharmageo.cm'
            AND deleted_at IS NULL
        """)
        
        admin = cursor.fetchone()
        
        if not admin:
            print("❌ Utilisateur admin@pharmageo.cm NON TROUVÉ")
            print("\n📋 Utilisateurs existants :")
            cursor.execute("SELECT id, email, role FROM users WHERE deleted_at IS NULL")
            users = cursor.fetchall()
            for user in users:
                print(f"   - {user['email']} (role: {user['role']})")
            return False
        
        print("✅ Utilisateur trouvé :")
        print(f"   - ID : {admin['id']}")
        print(f"   - Email : {admin['email']}")
        print(f"   - Nom : {admin['first_name']} {admin['last_name']}")
        print(f"   - Rôle : {admin['role']}")
        print(f"   - Actif : {admin['is_active']}")
        print(f"   - Vérifié : {admin['is_verified']}")
        print(f"   - Créé le : {admin['created_at']}")
        
        # Vérifier le mot de passe
        print("\n🔑 Vérification du mot de passe...")
        test_password = "Test1234!"
        password_hash = admin['password_hash']
        
        print(f"   - Hash stocké : {password_hash[:50]}...")
        
        is_valid = pwd_ctx.verify(test_password, password_hash)
        
        if is_valid:
            print(f"   ✅ Mot de passe '{test_password}' VALIDE")
        else:
            print(f"   ❌ Mot de passe '{test_password}' INVALIDE")
            print("\n🔧 Réinitialisation du mot de passe...")
            
            # Générer un nouveau hash
            new_hash = pwd_ctx.hash(test_password)
            
            # Mettre à jour
            cursor.execute("""
                UPDATE users 
                SET password_hash = %s 
                WHERE id = %s
            """, (new_hash, admin['id']))
            conn.commit()
            
            print(f"   ✅ Mot de passe réinitialisé à '{test_password}'")
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 70)
        print("🎉 VÉRIFICATION TERMINÉE")
        print("=" * 70)
        print("\n📝 Credentials de test :")
        print(f"   Email : admin@pharmageo.cm")
        print(f"   Password : {test_password}")
        print("=" * 70)
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERREUR : {type(e).__name__}")
        print(f"Message : {str(e)}")
        return False

if __name__ == "__main__":
    check_admin()
