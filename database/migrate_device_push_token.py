#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Script de migration device_push_token
# Fichier    : database/migrate_device_push_token.py
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# Description: Ajoute la colonne device_push_token à la table users
# ============================================================

import pymysql
import sys
from pathlib import Path

# Configuration MySQL (XAMPP)
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '',
    'database': 'pharmageo_cm',
    'charset': 'utf8mb4'
}

def run_migration():
    """Exécute la migration pour ajouter device_push_token."""
    print("=" * 70)
    print("🔧 MIGRATION : Ajout colonne device_push_token")
    print("=" * 70)
    
    try:
        # Connexion à MySQL
        print("📡 Connexion à MySQL (XAMPP)...")
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("✅ Connexion réussie")
        
        # Vérifier si la colonne existe déjà
        print("\n🔍 Vérification de l'existence de la colonne...")
        cursor.execute("""
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = 'pharmageo_cm' 
            AND TABLE_NAME = 'users' 
            AND COLUMN_NAME = 'device_push_token'
        """)
        col_exists = cursor.fetchone()[0]
        
        if col_exists > 0:
            print("ℹ️  La colonne device_push_token existe déjà")
            print("✅ Aucune migration nécessaire")
        else:
            print("⚠️  La colonne device_push_token n'existe pas")
            print("🔧 Ajout de la colonne...")
            
            # Ajouter la colonne
            cursor.execute("""
                ALTER TABLE users 
                ADD COLUMN device_push_token VARCHAR(500) NULL 
                COMMENT 'Token push Capacitor/Firebase' 
                AFTER avatar_url
            """)
            conn.commit()
            print("✅ Colonne device_push_token ajoutée avec succès")
        
        # Vérification finale
        print("\n📊 Vérification de la structure de la table users...")
        cursor.execute("""
            SELECT 
                COLUMN_NAME,
                COLUMN_TYPE,
                IS_NULLABLE,
                COLUMN_COMMENT
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = 'pharmageo_cm'
            AND TABLE_NAME = 'users'
            AND COLUMN_NAME = 'device_push_token'
        """)
        
        result = cursor.fetchone()
        if result:
            print(f"✅ Colonne trouvée :")
            print(f"   - Nom : {result[0]}")
            print(f"   - Type : {result[1]}")
            print(f"   - Nullable : {result[2]}")
            print(f"   - Commentaire : {result[3]}")
        else:
            print("❌ Erreur : Colonne non trouvée après migration")
            return False
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 70)
        print("🎉 MIGRATION TERMINÉE AVEC SUCCÈS")
        print("=" * 70)
        print("\n📝 Prochaines étapes :")
        print("1. Redémarrer le backend : uvicorn app.main:app --reload --port 8001")
        print("2. Tester la connexion : python backend/test_login.py")
        print("=" * 70)
        
        return True
        
    except pymysql.Error as e:
        print(f"\n❌ ERREUR MySQL : {e}")
        print(f"Code erreur : {e.args[0]}")
        print(f"Message : {e.args[1]}")
        return False
        
    except Exception as e:
        print(f"\n❌ ERREUR INATTENDUE : {type(e).__name__}")
        print(f"Message : {str(e)}")
        return False

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
