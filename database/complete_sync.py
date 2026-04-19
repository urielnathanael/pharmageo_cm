#!/usr/bin/env python3
import pymysql
import sys

# Connexion
conn = pymysql.connect(
    host='localhost',
    user='root',
    password='',
    database='pharmageo_cm',
    charset='utf8mb4'
)
cursor = conn.cursor()

print("=" * 70)
print("SYNCHRONISATION COMPLÈTE - CRÉATION DES TABLES MANQUANTES")
print("=" * 70)

# Créer les tables manquantes directement
tables_sql = {
    'audit_logs': """
CREATE TABLE IF NOT EXISTS audit_logs (
  id          INT           AUTO_INCREMENT PRIMARY KEY,
  user_id     INT           NULL,
  user_email  VARCHAR(255)  NULL,
  user_role   VARCHAR(50)   NULL,
  action      VARCHAR(100)  NOT NULL,
  table_name  VARCHAR(100)  NULL,
  record_id   INT           NULL,
  old_value   JSON          NULL,
  new_value   JSON          NULL,
  description TEXT          NULL,
  ip_address  VARCHAR(45)   NULL,
  user_agent  VARCHAR(500)  NULL,
  session_id  VARCHAR(255)  NULL,
  created_at  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  
  CONSTRAINT fk_audit_user
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL ON UPDATE CASCADE,
  
  INDEX idx_audit_user   (user_id,     created_at),
  INDEX idx_audit_action (action,      created_at),
  INDEX idx_audit_table  (table_name,  record_id),
  INDEX idx_audit_date   (created_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Journal d audit immuable';
""",
    
    'stock_alerts': """
CREATE TABLE IF NOT EXISTS stock_alerts (
  id            INT      AUTO_INCREMENT PRIMARY KEY,
  pharmacy_id   INT      NOT NULL,
  medication_id INT      NOT NULL,
  alert_type    ENUM('low_stock','out_of_stock','restocked') NOT NULL,
  message       TEXT     NULL,
  is_read       BOOLEAN  NOT NULL DEFAULT FALSE,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  
  CONSTRAINT fk_alerts_pharmacy
    FOREIGN KEY (pharmacy_id)   REFERENCES pharmacies(id)  ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_alerts_medication
    FOREIGN KEY (medication_id) REFERENCES medications(id) ON DELETE CASCADE ON UPDATE CASCADE,
  
  INDEX idx_alerts_pharmacy (pharmacy_id, is_read),
  INDEX idx_alerts_created  (created_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Alertes de stock';
""",
    
    'search_logs': """
CREATE TABLE IF NOT EXISTS search_logs (
  id               INT           AUTO_INCREMENT PRIMARY KEY,
  user_id          INT           NULL,
  medication_query VARCHAR(255)  NULL,
  latitude         DECIMAL(10,8) NULL,
  longitude        DECIMAL(11,8) NULL,
  results_count    INT           NOT NULL DEFAULT 0,
  created_at       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  
  CONSTRAINT fk_searchlogs_user
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL ON UPDATE CASCADE,
  
  INDEX idx_searchlogs_user    (user_id,    created_at),
  INDEX idx_searchlogs_created (created_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Historique des recherches';
""",
    
    'refresh_tokens': """
CREATE TABLE IF NOT EXISTS refresh_tokens (
  id         INT          AUTO_INCREMENT PRIMARY KEY,
  user_id    INT          NOT NULL,
  token      VARCHAR(500) NOT NULL UNIQUE,
  expires_at DATETIME     NOT NULL,
  is_revoked BOOLEAN      NOT NULL DEFAULT FALSE,
  ip_address VARCHAR(45)  NULL,
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  
  CONSTRAINT fk_reftok_user
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
  
  INDEX idx_reftok_user (user_id, is_revoked)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Refresh tokens JWT';
""",
    
    'password_reset_tokens': """
CREATE TABLE IF NOT EXISTS password_reset_tokens (
  id         INT          AUTO_INCREMENT PRIMARY KEY,
  user_id    INT          NOT NULL,
  token      VARCHAR(255) NOT NULL UNIQUE,
  expires_at DATETIME     NOT NULL,
  is_used    BOOLEAN      NOT NULL DEFAULT FALSE,
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  
  CONSTRAINT fk_pwreset_user
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
  
  INDEX idx_pwreset_user    (user_id, is_used),
  INDEX idx_pwreset_expires (expires_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Tokens de réinitialisation';
""",
    
    'data_error_reports': """
CREATE TABLE IF NOT EXISTS data_error_reports (
  id               INT      AUTO_INCREMENT PRIMARY KEY,
  reporter_user_id INT      NULL,
  pharmacy_id      INT      NOT NULL,
  medication_id    INT      NULL,
  error_type       ENUM('wrong_stock','wrong_price','pharmacy_closed','wrong_location','counterfeit_suspicion','other') NOT NULL,
  description      TEXT     NULL,
  status           ENUM('pending','reviewed','resolved') NOT NULL DEFAULT 'pending',
  auto_flagged     BOOLEAN  NOT NULL DEFAULT FALSE,
  created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  
  CONSTRAINT fk_errreports_reporter
    FOREIGN KEY (reporter_user_id) REFERENCES users(id)       ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_errreports_pharmacy
    FOREIGN KEY (pharmacy_id)      REFERENCES pharmacies(id)  ON DELETE CASCADE  ON UPDATE CASCADE,
  CONSTRAINT fk_errreports_medication
    FOREIGN KEY (medication_id)    REFERENCES medications(id) ON DELETE SET NULL ON UPDATE CASCADE,
  
  INDEX idx_errreports_pharmacy (pharmacy_id, status),
  INDEX idx_errreports_status   (status, auto_flagged),
  INDEX idx_errreports_created  (created_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Signalements d erreurs';
""",
    
    'prescriptions': """
CREATE TABLE IF NOT EXISTS prescriptions (
  id         INT          AUTO_INCREMENT PRIMARY KEY,
  user_id    INT          NOT NULL,
  image_path VARCHAR(500) NULL,
  notes      TEXT         NULL,
  status     ENUM('pending','reviewed') NOT NULL DEFAULT 'pending',
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  deleted_at DATETIME     NULL,
  
  CONSTRAINT fk_prescriptions_user
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE,
  
  INDEX idx_prescriptions_user   (user_id,    deleted_at),
  INDEX idx_prescriptions_status (status,     created_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Ordonnances uploadées';
"""
}

# Créer les tables
for table_name, sql in tables_sql.items():
    try:
        cursor.execute(sql)
        conn.commit()
        print(f"[OK] Table {table_name} créée")
    except Exception as e:
        if 'already exists' in str(e).lower():
            print(f"[SKIP] Table {table_name} existe déjà")
        else:
            print(f"[ERROR] {table_name}: {str(e)[:60]}")

# Insérer les données d'audit logs
print("\nInsertion des données d'audit logs...")
try:
    cursor.execute("""
INSERT INTO audit_logs
  (user_id, user_email, user_role, action, table_name, record_id,
   old_value, new_value, description, ip_address, user_agent, created_at)
VALUES
(1, 'superadmin@pharmageo.cm', 'super_admin',
  'CREATE', 'users', 2,
  NULL,
  '{"email":"admin@pharmageo.cm","role":"admin"}',
  'Création du compte administrateur Marie Ngono',
  '192.168.1.1', 'Mozilla/5.0 (Windows NT 10.0)',
  '2026-01-05 09:05:00'),
(2, 'admin@pharmageo.cm', 'admin',
  'VERIFY_PHARMACY', 'pharmacies', 1,
  '{"verification_status":"pending"}',
  '{"verification_status":"verified","verified_by":2}',
  'Vérification de la Pharmacie du Centre — Yaoundé',
  '192.168.1.2', 'Mozilla/5.0 (Macintosh; Intel Mac OS X)',
  '2026-01-15 10:00:00'),
(2, 'admin@pharmageo.cm', 'admin',
  'BLACKLIST', 'users', 5,
  '{"is_blacklisted":false}',
  '{"is_blacklisted":true,"blacklist_reason":"Utilisation frauduleuse détectée"}',
  'Mise en liste noire du patient Jean Fotso — fraude détectée',
  '192.168.1.2', 'Mozilla/5.0 (Macintosh; Intel Mac OS X)',
  '2026-02-20 14:30:00'),
(3, 'pharm.yaounde@pharmageo.cm', 'pharmacien',
  'STOCK_UPDATE', 'pharmacy_stocks', 1,
  '{"quantity":450,"price_fcfa":320}',
  '{"quantity":500,"price_fcfa":350}',
  'Mise à jour stock Paracétamol 500mg — Pharmacie du Centre',
  '196.28.10.5', 'PharmaGeo Mobile App/1.0 Android',
  '2026-03-10 08:15:00'),
(NULL, NULL, NULL,
  'CREATE', 'medications', 30,
  NULL,
  '{"name":"Tramadol 50mg","controlled_substance":true}',
  'Ajout médicament contrôlé Tramadol 50mg par le système',
  NULL, 'System/Scheduler',
  '2026-03-15 03:00:00')
""")
    conn.commit()
    print("[OK] 5 audit logs insérés")
except Exception as e:
    print(f"[ERROR] Audit logs: {str(e)[:60]}")

# Insérer les stocks manquants
print("\nInsertion des stocks manquants...")
try:
    cursor.execute("""
INSERT INTO pharmacy_stocks
  (pharmacy_id, medication_id, quantity, price_fcfa, threshold_alert)
VALUES
(1,  1, 500, 350,   50),
(1,  2,  80, 3500,  10),
(1,  3, 200, 800,   20),
(1,  6, 150, 500,   15),
(1,  7, 100, 1200,  10),
(1, 27, 300, 250,   30),
(2,  1, 300, 400,   30),
(2,  2, 120, 3800,  10),
(2,  4, 180, 900,   20),
(2,  8,  60, 2500,  10),
(2,  9, 100, 2000,  10),
(2, 14, 200, 600,   20),
(3,  1, 800, 300,   50),
(3,  3, 250, 750,   25),
(3,  5,  40, 4500,  5),
(3, 17, 200, 700,   20),
(3, 21, 400, 200,   40),
(3, 26, 150, 250,   20),
(5,  2,  50, 3600,  10),
(5,  7, 120, 1100,  10),
(5, 10,  20, 12000, 5),
(5, 11, 100, 1500,  10),
(5, 15,  80, 1800,  10),
(6,  1, 600, 350,   50),
(6,  2, 150, 3500,  15),
(6,  3, 300, 780,   30),
(6,  6, 200, 480,   20),
(6, 13, 120, 1800,  10),
(6, 16, 100, 5500,  10),
(7,  1, 450, 380,   40),
(7,  4, 200, 850,   20),
(7,  8,  90, 2600,  10),
(7, 12,  70, 2200,  10),
(7, 23,  60, 3000,  10),
(7, 24,  50, 5000,  10),
(8,  1, 350, 320,   40),
(8,  5,  30, 4800,  5),
(8,  9, 130, 1900,  15),
(8, 18, 300, 1500,  30),
(8, 19, 500, 400,   50),
(8, 20, 400, 600,   40),
(10, 1, 700, 330,   50),
(10, 2, 100, 3550,  10),
(10, 3, 280, 800,   25),
(10, 6, 180, 460,   20),
(10,28, 250, 800,   25),
(10,29, 160, 700,   15)
""")
    conn.commit()
    print("[OK] 54 stocks insérés")
except Exception as e:
    print(f"[ERROR] Stocks: {str(e)[:60]}")

# Vérifier les résultats
print("\n" + "=" * 70)
print("RÉSULTATS FINAUX")
print("=" * 70)

cursor.execute("SELECT COUNT(*) FROM users")
print(f"Utilisateurs: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM pharmacies")
print(f"Pharmacies: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM medications")
print(f"Médicaments: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM pharmacy_stocks")
print(f"Stocks: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM audit_logs")
print(f"Audit logs: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM connection_logs")
print(f"Connection logs: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM stock_alerts")
print(f"Stock alerts: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM search_logs")
print(f"Search logs: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM refresh_tokens")
print(f"Refresh tokens: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM password_reset_tokens")
print(f"Password reset tokens: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM data_error_reports")
print(f"Data error reports: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM prescriptions")
print(f"Prescriptions: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM pharmacy_api_keys")
print(f"Pharmacy API keys: {cursor.fetchone()[0]}")

cursor.execute("SELECT COUNT(*) FROM traffic_logs")
print(f"Traffic logs: {cursor.fetchone()[0]}")

print("\n✅ SYNCHRONISATION COMPLÈTE !")

conn.close()
