-- ============================================================
-- PharmaGeo CM — Migration : ajout colonne manquante
-- Fichier    : database/migration_add_device_push_token.sql
-- Auteur     : Nathanael Ketsiam
-- Version    : 1.0 | Avril 2026
-- Usage      : Exécuter UNE SEULE FOIS dans MySQL/phpMyAdmin
--              SOURCE migration_add_device_push_token.sql;
-- ============================================================

-- Bug #2 : Le modèle SQLAlchemy (User) définit 'device_push_token'
-- mais cette colonne n'existe pas dans la table MySQL.
-- Cela provoque une erreur 500 :
--   "Unknown column 'users.device_push_token' in 'field list'"

-- Vérifier si la colonne existe déjà avant d'ajouter
SET @db_name = DATABASE();
SET @table_name = 'users';
SET @col_name = 'device_push_token';

SET @col_exists = (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = @db_name
      AND TABLE_NAME   = @table_name
      AND COLUMN_NAME  = @col_name
);

-- Ajout conditionnel (compatible MySQL 5.7+)
SET @sql = IF(
    @col_exists = 0,
    'ALTER TABLE users ADD COLUMN device_push_token VARCHAR(500) NULL DEFAULT NULL AFTER avatar_url',
    'SELECT "Colonne device_push_token déjà présente — migration ignorée" AS info'
);

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Vérification finale
SELECT 
    COLUMN_NAME,
    DATA_TYPE,
    CHARACTER_MAXIMUM_LENGTH,
    IS_NULLABLE,
    COLUMN_DEFAULT
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = DATABASE()
  AND TABLE_NAME   = 'users'
  AND COLUMN_NAME  = 'device_push_token';
