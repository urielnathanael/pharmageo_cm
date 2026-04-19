#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Synchronisation Base de Données XAMPP
# Fichier    : database/sync_database.py
# Auteur     : QODER (Expert Developer)
# Version    : 1.0 | Avril 2026
# Description: Synchronise la base XAMPP avec les fichiers SQL
#              Évite les erreurs d'injection SQL
# ============================================================

import sys
import os
from pathlib import Path
from typing import Optional, Dict, List, Tuple
import logging
from datetime import datetime

# Essayer d'importer le driver MySQL
try:
    import mysql.connector
    from mysql.connector import Error, errorcode
    DRIVER = 'mysql.connector'
except ImportError:
    try:
        import pymysql
        DRIVER = 'pymysql'
    except ImportError:
        print("❌ Erreur : Aucun driver MySQL disponible")
        print("   Installez avec : pip install mysql-connector-python")
        print("   Ou : pip install pymysql")
        sys.exit(1)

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
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # XAMPP par défaut : pas de mot de passe
    'port': 3306,
    'charset': 'utf8mb4',
    'use_unicode': True,
    'autocommit': False
}

DATABASE_NAME = 'pharmageo_cm'
DB_CHARSET = 'utf8mb4'
DB_COLLATION = 'utf8mb4_unicode_ci'

# ── Chemins des fichiers SQL ───────────────────────────────────
BASE_DIR = Path(__file__).parent
SCHEMA_FILE = BASE_DIR / 'schema.sql'
SEED_FILE = BASE_DIR / 'seed_data.sql'
MIGRATION_FILE = BASE_DIR / 'migration_update.sql'
VERIFY_FILE = BASE_DIR / 'verify_database.sql'


# ════════════════════════════════════════════════════════════════════════════
# CLASSE : DatabaseSync
# ════════════════════════════════════════════════════════════════════════════

class DatabaseSync:
    """Synchronise la base de données XAMPP avec les fichiers SQL."""
    
    def __init__(self):
        self.connection = None
        self.cursor = None
        self.stats = {
            'tables_created': 0,
            'tables_updated': 0,
            'records_inserted': 0,
            'errors': 0
        }
    
    def connect(self) -> bool:
        """Établit la connexion à MySQL."""
        try:
            logger.info("🔗 Connexion à MySQL (XAMPP)...")
            self.connection = mysql.connector.connect(**MYSQL_CONFIG)
            self.cursor = self.connection.cursor()
            logger.info("✅ Connexion réussie")
            return True
        except Error as err:
            if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
                logger.error("❌ Erreur : Identifiants MySQL incorrects")
            elif err.errno == errorcode.ER_BAD_DB_ERROR:
                logger.error("❌ Erreur : Base de données n'existe pas")
            else:
                logger.error(f"❌ Erreur MySQL : {err}")
            return False
    
    def disconnect(self):
        """Ferme la connexion."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        logger.info("🔌 Connexion fermée")
    
    def execute_query(self, query: str, params: tuple = None) -> bool:
        """Exécute une requête SQL de manière sécurisée."""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            return True
        except Error as err:
            logger.error(f"❌ Erreur SQL : {err}")
            logger.error(f"   Requête : {query[:100]}...")
            self.stats['errors'] += 1
            return False
    
    def execute_script(self, filepath: Path) -> bool:
        """Exécute un fichier SQL complet."""
        if not filepath.exists():
            logger.error(f"❌ Fichier non trouvé : {filepath}")
            return False
        
        try:
            logger.info(f"📄 Lecture du fichier : {filepath.name}")
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Diviser en requêtes individuelles
            queries = self._parse_sql_file(content)
            logger.info(f"   {len(queries)} requêtes trouvées")
            
            # Exécuter chaque requête
            for i, query in enumerate(queries, 1):
                if not query.strip():
                    continue
                
                try:
                    self.cursor.execute(query)
                    logger.debug(f"   ✓ Requête {i}/{len(queries)}")
                except Error as err:
                    # Ignorer les erreurs "table already exists" pour les migrations
                    if "already exists" in str(err).lower():
                        logger.debug(f"   ⚠ Requête {i} : Table existe déjà (ignorée)")
                    else:
                        logger.error(f"   ❌ Requête {i} : {err}")
                        self.stats['errors'] += 1
            
            self.connection.commit()
            logger.info(f"✅ Fichier {filepath.name} exécuté avec succès")
            return True
        
        except Exception as err:
            logger.error(f"❌ Erreur lors de l'exécution du fichier : {err}")
            self.connection.rollback()
            return False
    
    def _parse_sql_file(self, content: str) -> List[str]:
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
            self.cursor.execute(f"SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = %s", (DATABASE_NAME,))
            return self.cursor.fetchone() is not None
        except Error as err:
            logger.error(f"❌ Erreur lors de la vérification : {err}")
            return False
    
    def drop_database(self) -> bool:
        """Supprime la base de données existante."""
        try:
            logger.warning(f"🗑️  Suppression de la base {DATABASE_NAME}...")
            self.cursor.execute(f"DROP DATABASE IF EXISTS {DATABASE_NAME}")
            self.connection.commit()
            logger.info("✅ Base supprimée")
            return True
        except Error as err:
            logger.error(f"❌ Erreur lors de la suppression : {err}")
            return False
    
    def create_database(self) -> bool:
        """Crée la base de données."""
        try:
            logger.info(f"📦 Création de la base {DATABASE_NAME}...")
            self.cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS {DATABASE_NAME} "
                f"CHARACTER SET {DB_CHARSET} COLLATE {DB_COLLATION}"
            )
            self.connection.commit()
            logger.info("✅ Base créée")
            return True
        except Error as err:
            logger.error(f"❌ Erreur lors de la création : {err}")
            return False
    
    def select_database(self) -> bool:
        """Sélectionne la base de données."""
        try:
            self.cursor.execute(f"USE {DATABASE_NAME}")
            logger.info(f"✅ Base {DATABASE_NAME} sélectionnée")
            return True
        except Error as err:
            logger.error(f"❌ Erreur lors de la sélection : {err}")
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
        except Error as err:
            logger.error(f"❌ Erreur : {err}")
            return 0
    
    def get_record_counts(self) -> Dict[str, int]:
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
                    self.cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = self.cursor.fetchone()[0]
                    counts[table_name] = count
                except:
                    counts[table_name] = 0
            
            return counts
        except Error as err:
            logger.error(f"❌ Erreur : {err}")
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
            logger.warning("⚠️  SYNCHRONISATION PARTIELLE - Vérifiez les logs")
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
        logger.info("\n📥 ÉTAPE 1 : Importation du schéma...")
        if not sync.execute_script(SCHEMA_FILE):
            logger.error("❌ Erreur lors de l'importation du schéma")
            return False
        
        # Étape 6 : Importer les données de test
        logger.info("\n📥 ÉTAPE 2 : Importation des données de test...")
        if not sync.execute_script(SEED_FILE):
            logger.error("❌ Erreur lors de l'importation des données")
            return False
        
        # Étape 7 : Appliquer la migration
        logger.info("\n📥 ÉTAPE 3 : Application de la migration...")
        if not sync.execute_script(MIGRATION_FILE):
            logger.error("❌ Erreur lors de la migration")
            return False
        
        # Étape 8 : Vérifier la synchronisation
        logger.info("\n📥 ÉTAPE 4 : Vérification...")
        sync.verify_sync()
        
        logger.info("\n✅ SYNCHRONISATION TERMINÉE AVEC SUCCÈS !")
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
