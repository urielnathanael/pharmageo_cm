#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Réinitialisation de tous les mots de passe
# Fichier    : database/reset_all_passwords.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Réinitialise tous les mots de passe à Test1234!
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

def reset_all_passwords():
    """Réinitialise tous les mots de passe."""
    print("=" * 80)
    print("🔧 RÉINITIALISATION DE TOUS LES MOTS DE PASSE")
    print("=" * 80)
    
    new_password = "Test1234!"
    
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        # Récupérer tous les utilisateurs
        cursor.execute("""
            SELECT id, email, first_name, last_name, role
            FROM users
            WHERE deleted_at IS NULL
            ORDER BY id
        """)
        
        users = cursor.fetchall()
        
        if not users:
            print("❌ Aucun utilisateur trouvé")
            return
        
        print(f"\n📊 {len(users)} utilisateur(s) trouvé(s)")
        print(f"🔑 Nouveau mot de passe : {new_password}\n")
        
        # Générer le nouveau hash
        new_hash = pwd_ctx.hash(new_password)
        
        updated_count = 0
        
        for user in users:
            print(f"🔧 Réinitialisation : {user['email']} ({user['role']})...", end=" ")
            
            # Mettre à jour le mot de passe
            cursor.execute("""
                UPDATE users 
                SET password_hash = %s 
                WHERE id = %s
            """, (new_hash, user['id']))
            
            print("✅")
            updated_count += 1
        
        # Commit
        conn.commit()
        
        print(f"\n{'=' * 80}")
        print(f"✅ {updated_count} mot(s) de passe réinitialisé(s) avec succès")
        print(f"{'=' * 80}")
        
        print(f"\n📋 CREDENTIALS DE CONNEXION POUR TOUS LES UTILISATEURS :")
        print(f"{'─' * 80}")
        
        for user in users:
            print(f"   📧 {user['email']:<35} 🔑 {new_password}")
        
        print(f"{'─' * 80}")
        
        print(f"\n💡 EXEMPLES DE CONNEXION :")
        print(f"   - Super Admin : superadmin@pharmageo.cm / {new_password}")
        print(f"   - Admin       : admin@pharmageo.cm / {new_password}")
        print(f"   - Pharmacien  : pharm.yaounde@pharmageo.cm / {new_password}")
        print(f"   - Patient     : patient1@gmail.com / {new_password}")
        
        print(f"\n{'=' * 80}")
        print("🎉 RÉINITIALISATION TERMINÉE")
        print(f"{'=' * 80}")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"\n❌ ERREUR : {type(e).__name__}")
        print(f"Message : {str(e)}")

if __name__ == "__main__":
    reset_all_passwords()
