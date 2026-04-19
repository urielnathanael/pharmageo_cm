#!/usr/bin/env python3
# ============================================================
# PharmaGeo CM — Script d'ajout automatique des tables manquantes
# Fichier    : backend/scripts/add_missing_tables.py
# Usage      : python scripts/add_missing_tables.py
# ============================================================

import sys
from pathlib import Path

# Ajouter le dossier backend au path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from app.core.database import engine


def add_missing_tables():
    """Ajoute les tables pharmacy_api_keys et traffic_logs si elles n'existent pas."""
    
    print("=" * 60)
    print("🚀 PharmaGeo CM — Ajout des tables manquantes")
    print("=" * 60)
    
    try:
        with engine.connect() as conn:
            # Vérifier les tables existantes
            result = conn.execute(text("SHOW TABLES"))
            existing_tables = [row[0] for row in result]
            print(f"\n📊 Tables existantes: {len(existing_tables)}")
            for table in sorted(existing_tables):
                print(f"   ✅ {table}")
            
            # ============================================================
            # 1. TABLE : pharmacy_api_keys
            # ============================================================
            if 'pharmacy_api_keys' not in existing_tables:
                print("\n🔧 Création de la table: pharmacy_api_keys")
                
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS pharmacy_api_keys (
                      id              INT           AUTO_INCREMENT PRIMARY KEY,
                      pharmacy_id     INT           NOT NULL,
                      api_key         VARCHAR(100)  NOT NULL UNIQUE COMMENT 'Clé publique pk_live_xxx',
                      api_secret_hash VARCHAR(255)  NOT NULL COMMENT 'Hash SHA-256 du secret sk_live_xxx',
                      is_active       BOOLEAN       NOT NULL DEFAULT TRUE,
                      last_used_at    DATETIME      NULL     COMMENT 'Dernière utilisation',
                      created_at      DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
                      created_by      INT           NULL     COMMENT 'Admin qui a généré la clé',
                      revoked_at      DATETIME      NULL     COMMENT 'Date de révocation',
                      revoked_by      INT           NULL     COMMENT 'Admin qui a révoqué',
                      revoked_reason  TEXT          NULL     COMMENT 'Motif de révocation',
                      
                      CONSTRAINT fk_api_keys_pharmacy
                        FOREIGN KEY (pharmacy_id) REFERENCES pharmacies(id)
                        ON DELETE CASCADE ON UPDATE CASCADE,
                      CONSTRAINT fk_api_keys_created_by
                        FOREIGN KEY (created_by) REFERENCES users(id)
                        ON DELETE SET NULL ON UPDATE CASCADE,
                      CONSTRAINT fk_api_keys_revoked_by
                        FOREIGN KEY (revoked_by) REFERENCES users(id)
                        ON DELETE SET NULL ON UPDATE CASCADE,
                      
                      INDEX idx_api_keys_pharmacy (pharmacy_id, is_active),
                      INDEX idx_api_keys_key      (api_key),
                      INDEX idx_api_keys_active   (is_active, revoked_at)
                    ) ENGINE=InnoDB
                      DEFAULT CHARSET=utf8mb4
                      COLLATE=utf8mb4_unicode_ci
                      COMMENT='Clés API pour intégration pharmacies partenaires';
                """))
                conn.commit()
                print("   ✅ Table pharmacy_api_keys créée avec succès!")
            else:
                print("\n   ⏭️  Table pharmacy_api_keys existe déjà")
            
            # ============================================================
            # 2. TABLE : traffic_logs
            # ============================================================
            if 'traffic_logs' not in existing_tables:
                print("\n🔧 Création de la table: traffic_logs")
                
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS traffic_logs (
                      id              INT            AUTO_INCREMENT PRIMARY KEY,
                      user_id         INT            NULL     COMMENT 'Utilisateur qui a demandé',
                      origin_lat      DECIMAL(10,8)  NOT NULL,
                      origin_lng      DECIMAL(11,8)  NOT NULL,
                      dest_lat        DECIMAL(10,8)  NOT NULL,
                      dest_lng        DECIMAL(11,8)  NOT NULL,
                      pharmacy_id     INT            NULL     COMMENT 'Pharmacie de destination',
                      distance_km     DECIMAL(5,2)   NULL     COMMENT 'Distance calculée',
                      duration_min    INT            NULL     COMMENT 'Durée estimée (minutes)',
                      traffic_level   ENUM('light','moderate','heavy','severe') NULL,
                      mode            ENUM('driving','walking','bicycling') NOT NULL DEFAULT 'driving',
                      created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
                      
                      CONSTRAINT fk_traffic_user
                        FOREIGN KEY (user_id) REFERENCES users(id)
                        ON DELETE SET NULL ON UPDATE CASCADE,
                      CONSTRAINT fk_traffic_pharmacy
                        FOREIGN KEY (pharmacy_id) REFERENCES pharmacies(id)
                        ON DELETE SET NULL ON UPDATE CASCADE,
                      
                      INDEX idx_traffic_user     (user_id, created_at),
                      INDEX idx_traffic_pharmacy (pharmacy_id, created_at),
                      INDEX idx_traffic_created  (created_at)
                    ) ENGINE=InnoDB
                      DEFAULT CHARSET=utf8mb4
                      COLLATE=utf8mb4_unicode_ci
                      COMMENT='Historique des requêtes de calcul d''itinéraire avec trafic';
                """))
                conn.commit()
                print("   ✅ Table traffic_logs créée avec succès!")
            else:
                print("\n   ⏭️  Table traffic_logs existe déjà")
            
            # ============================================================
            # VÉRIFICATION FINALE
            # ============================================================
            result = conn.execute(text("SHOW TABLES"))
            final_tables = [row[0] for row in result]
            
            print("\n" + "=" * 60)
            print("✅ RÉSULTAT FINAL")
            print("=" * 60)
            print(f"\n📊 Total des tables: {len(final_tables)}")
            for table in sorted(final_tables):
                marker = "⭐ NOUVELLE" if table in ['pharmacy_api_keys', 'traffic_logs'] and table not in existing_tables else ""
                print(f"   ✅ {table} {marker}")
            
            if len(final_tables) >= 14:
                print("\n🎉 SUCCÈS! Toutes les tables sont maintenant présentes!")
                print("💡 Le backend va fonctionner correctement maintenant.")
            else:
                print(f"\n⚠️  Attention: {14 - len(final_tables)} table(s) manquante(s)")
            
            conn.close()
            
    except Exception as e:
        print(f"\n❌ ERREUR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    success = add_missing_tables()
    sys.exit(0 if success else 1)
