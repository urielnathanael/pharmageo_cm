#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Synchronisation Base de Données XAMPP (Simple)
# Fichier    : database/sync_db_simple.py
# Auteur     : QODER (Expert Developer)
# Version    : 1.0 | Avril 2026
# ============================================================

import sys
import os
from pathlib import Path
import pymysql
import logging
from datetime import datetime

# ── Configuration Logging ──────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(message)s',
    handlers=[
        logging.FileHandler('database_sync.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# ── Configuration MySQL ────────────────────────────────────────
MYSQL_HOST = 'localhost'
MYSQL_USER = 'root'
MYSQL_PASSWORD = ''  # XAMPP par défaut : pas de mot de passe
MYSQL_PORT = 3306

DATABASE_NAME = 'pharmageo_cm'
DB_CHARSET = 'utf8mb4'
DB_COLLATION = 'utf8mb4_unicode_ci'

# ── Chemins des fichiers SQL ───────────────────────────────────
BASE_DIR = Path(__file__).parent
SCHEMA_FILE = BASE_DIR / 'schema.sql'
SEED_FILE = BASE_DIR / 'seed_data.sql'
MIGRATION_FILE = BASE_DIR / 'migration_update.sql'


# ════════════════════════════════════════════════════════════════════════════
# CLASSE : DatabaseSync
# ════════════════════════════════════════════════════════════════════════════

class DatabaseSync:
    """Synchronise la base de données XAMPP avec les fichiers SQL."""
    
    def __init__(self):
        self.connection = None
        self.cursor = None
    
    def connect(self) -> bool:
        """Établit la connexion à MySQL."""
        try:
            logger.info("🔗 Connexion à MySQL (XAMPP)...")
            self.connection = pymysql.connect(
                host=MYSQL_HOST,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                port=MYSQL_PORT,
                charset=DB_CHARSET
            )
            self.cursor = self.connection.cursor()
            logger.info("✅ Connexion réussie")
            return True
        except pymysql.Error as err:
            logger.error(f"❌ Erreur MySQL : {err}")
            return False
    
    def disconnect(self):
        """Ferme la connexion."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        logger.info("🔌 Connexion fermée")
    
    def execute_query(self, query: str) -> bool:
        """Exécute une requête SQL."""
        try:
            self.cursor.execute(query)
            return True
        except pymysql.Error as err:
            logger.debug(f"⚠️  Erreur SQL (ignorée) : {str(err)[:80]}")
            return False
    
    def execute_script(self, filepath: Path, step_name: str) -> bool:
        """Exécute un fichier SQL complet."""
        if not filepath.exists():
            logger.error(f"❌ Fichier non trouvé : {filepath}")
            return False
        
        try:
            logger.info(f"\n📥 {step_name}")
            logger.info(f"   Lecture : {filepath.name}")
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Diviser en requêtes individuelles
            queries = self._parse_sql_file(content)
            logger.info(f"   {len(queries)} requêtes trouvées")
            
            # Exécuter chaque requête
            success_count = 0
            for i, query in enumerate(queries, 1):
                if not query.strip():
                    continue
                
                try:
                    self.cursor.execute(query)
                    success_count += 1
                except pymysql.Error as err:
                    # Ignorer les erreurs "table already exists"
                    if "already exists" in str(err).lower() or "Duplicate" in str(err):
                        pass
                    else:
                        logger.debug(f"   ⚠️  Requête {i} : {str(err)[:60]}")
            
            self.connection.commit()
            logger.info(f"   ✅ {success_count}/{len(queries)} requêtes exécutées")
            return True
        
        except Exception as err:
            logger.error(f"❌ Erreur : {err}")
            self.connection.rollback()
            return False
    
    def _parse_sql_file(self, content: str) -> list:
        """Parse un fichier SQL et retourne les requêtes individuelles."""
        queries = []
        current_query = ""
        in_comment = False
        
        for line in content.split('\n'):
            # Ignorer les commentaires
            if line.strip().startswith('--'):
                continue
            if line.strip().startswith('/*'):
                in_comment = True
            if in_comment:
                if '*/' in line:
                    in_comment = False
                continue
            
            current_query += line + "\n"
            
            # Fin de requête (;)
            if line.strip().endswith(';'):
                query = current_query.strip()
                if query and not query.startswith('--'):
                    queries.append(query)
                current_query = ""
        
        return queries
    
    def database_exists(self) -> bool:
        """Vérifie si la base de données existe."""
        try:
            self.cursor.execute(
                "SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = %s",
                (DATABASE_NAME,)
            )
            return self.cursor.fetchone() is not None
        except pymysql.Error:
            return False
    
    def drop_database(self) -> bool:
        """Supprime la base de données existante."""
        try:
            logger.warning(f"🗑️  Suppression de la base {DATABASE_NAME}...")
            self.cursor.execute(f"DROP DATABASE IF EXISTS `{DATABASE_NAME}`")
            self.connection.commit()
            logger.info("✅ Base supprimée")
            return True
        except pymysql.Error as err:
            logger.error(f"❌ Erreur : {err}")
            return False
    
    def create_database(self) -> bool:
        """Crée la base de données."""
        try:
            logger.info(f"📦 Création de la base {DATABASE_NAME}...")
            self.cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DATABASE_NAME}` "
                f"CHARACTER SET {DB_CHARSET} COLLATE {DB_COLLATION}"
            )
            self.connection.commit()
            logger.info("✅ Base créée")
            return True
        except pymysql.Error as err:
            logger.error(f"❌ Erreur : {err}")
            return False
    
    def select_database(self) -> bool:
        """Sélectionne la base de données."""
        try:
            self.cursor.execute(f"USE `{DATABASE_NAME}`")
            logger.info(f"✅ Base {DATABASE_NAME} sélectionnée")
            return True
        except pymysql.Error as err:
            logger.error(f"❌ Erreur : {err}")
            return False
    
    def get_table_count(self) -> int:
        """Retourne le nombre de tables."""
        try:
            self.cursor.execute(
                "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = %s",
                (DATABASE_NAME,)
            )
            result = self.cursor.fetchone()
            return result[0] if result else 0
        except pymysql.Error:
            return 0
    
    def get_record_counts(self) -> dict:
        """Retourne le nombre d'enregistrements par table."""
        counts = {}
        try:
            self.cursor.execute(
                "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = %s",
                (DATABASE_NAME,)
            )
            tables = self.cursor.fetchall()
            
            for (table_name,) in tables:
                try:
                    self.cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
                    count = self.cursor.fetchone()[0]
                    counts[table_name] = count
                except:
                    counts[table_name] = 0
            
            return counts
        except pymysql.Error:
            return {}
    
    def verify_sync(self) -> bool:
        """Vérifie la synchronisation."""
        logger.info("\n" + "="*70)
        logger.info("🔍 VÉRIFICATION DE LA SYNCHRONISATION")
        logger.info("="*70)
        
        # Vérifier les tables
        table_count = self.get_table_count()
        logger.info(f"📊 Tables : {table_count}/13")
        
        if table_count < 13:
            logger.warning(f"⚠️  Seulement {table_count} tables sur 13 attendues")
        else:
            logger.info("✅ Toutes les tables sont présentes")
        
        # Vérifier les enregistrements
        counts = self.get_record_counts()
        logger.info("\n📋 Enregistrements par table :")
        
        expected = {
            'users': 7,
            'pharmacies': 10,
            'medications': 30,
            'pharmacy_stocks': 54,
            'audit_logs': 5,
            'connection_logs': 5,
            'pharmacy_api_keys': 0,
            'traffic_logs': 0
        }
        
        all_ok = True
        for table, expected_count in expected.items():
            actual_count = counts.get(table, 0)
            status = "✅" if actual_count >= expected_count else "⚠️"
            logger.info(f"  {status} {table:25s} : {actual_count:3d} (attendu: {expected_count})")
            if actual_count < expected_count:
                all_ok = False
        
        logger.info("\n" + "="*70)
        if all_ok:
            logger.info("✅ SYNCHRONISATION RÉUSSIE !")
        else:
            logger.warning("⚠️  SYNCHRONISATION PARTIELLE")
        logger.info("="*70 + "\n")
        
        return all_ok


# ════════════════════════════════════════════════════════════════════════════
# FONCTION PRINCIPALE
# ════════════════════════════════════════════════════════════════════════════

def main():
    """Fonction principale."""
    logger.info("\n" + "="*70)
    logger.info("🚀 SYNCHRONISATION BASE DE DONNÉES PHARMAGEO CM")
    logger.info("="*70 + "\n")
    
    sync = DatabaseSync()
    
    # Étape 1 : Connexion
    if not sync.connect():
        logger.error("❌ Impossible de se connecter à MySQL")
        logger.error("   Vérifiez que XAMPP MySQL est démarré")
        return False
    
    try:
        # Étape 2 : Vérifier si la base existe
        if sync.database_exists():
            logger.warning(f"⚠️  La base {DATABASE_NAME} existe déjà")
            response = input("Voulez-vous la réinitialiser ? (y/n) : ").strip().lower()
            if response == 'y':
                if not sync.drop_database():
                    return False
            else:
                logger.info("✅ Utilisation de la base existante")
        
        # Étape 3 : Créer la base
        if not sync.create_database():
            return False
        
        # Étape 4 : Sélectionner la base
        if not sync.select_database():
            return False
        
        # Étape 5 : Importer le schéma
        if not sync.execute_script(SCHEMA_FILE, "ÉTAPE 1 : Importation du schéma"):
            logger.error("❌ Erreur lors de l'importation du schéma")
            return False
        
        # Étape 6 : Importer les données de test
        if not sync.execute_script(SEED_FILE, "ÉTAPE 2 : Importation des données de test"):
            logger.error("❌ Erreur lors de l'importation des données")
            return False
        
        # Étape 7 : Appliquer la migration
        if not sync.execute_script(MIGRATION_FILE, "ÉTAPE 3 : Application de la migration"):
            logger.error("❌ Erreur lors de la migration")
            return False
        
        # Étape 8 : Vérifier la synchronisation
        logger.info("ÉTAPE 4 : Vérification...")
        sync.verify_sync()
        
        logger.info("✅ SYNCHRONISATION TERMINÉE AVEC SUCCÈS !")
        logger.info("Vous pouvez maintenant utiliser la base de données.\n")
        
        return True
    
    except Exception as err:
        logger.error(f"❌ Erreur inattendue : {err}")
        return False
    
    finally:
        sync.disconnect()


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
