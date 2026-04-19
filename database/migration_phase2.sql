-- ============================================================
-- PharmaGeo CM — Migration Phase 2
-- Fichier : database/migration_phase2.sql
-- Auteur  : Nathanael Ketsiam
-- Version : 1.0 | Avril 2026
-- Usage   : Exécuter dans phpMyAdmin après avoir importé pharmageo_cm.sql
--
-- Tables ajoutées conformément à pharmafind_structure.md :
--   1. user_identities   → Vérification CNI/Passeport (KYC)
--   2. consent_logs      → Traçabilité RGPD des consentements
--   3. security_alerts   → Alertes de sécurité (tentatives, anomalies)
--   4. email_verifications → Tokens de vérification d'email
-- ============================================================

USE `pharmageo_cm`;

-- ══════════════════════════════════════════════════════════════════════════
-- 1. user_identities — Identité vérifiée KYC (CNI / Passeport)
-- Règle structure.md : vérification à 3 niveaux, unicité téléphone/pièce
-- ══════════════════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS `user_identities` (
  `id`                   INT(11)      NOT NULL AUTO_INCREMENT,
  `user_id`              INT(11)      NOT NULL,
  `document_type`        ENUM('cni','passport','residence_permit') NOT NULL DEFAULT 'cni',
  `document_number_hash` VARCHAR(255) NOT NULL COMMENT 'Hash SHA-256+sel — jamais en clair',
  `document_path`        VARCHAR(500) DEFAULT NULL COMMENT 'Chemin fichier — supprimé après validation',
  `kyc_status`           ENUM('pending','approved','rejected') NOT NULL DEFAULT 'pending',
  `kyc_reviewed_by`      INT(11)      DEFAULT NULL COMMENT 'Admin ayant validé',
  `kyc_reviewed_at`      DATETIME     DEFAULT NULL,
  `kyc_rejection_reason` TEXT         DEFAULT NULL,
  `document_expires_at`  DATE         DEFAULT NULL COMMENT 'Expiration pièce (passeport)',
  `created_at`           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `deleted_at`           DATETIME     DEFAULT NULL COMMENT 'Soft delete — doc supprimé 48h après validation (RÈGLE 8)',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_document_hash` (`document_number_hash`) COMMENT 'Anti-double inscription — RÈGLE structure.md P.2',
  KEY `fk_identity_user` (`user_id`),
  KEY `idx_kyc_status` (`kyc_status`),
  CONSTRAINT `fk_identity_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_identity_reviewer` FOREIGN KEY (`kyc_reviewed_by`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Pièces d identité KYC — documents supprimés 48h après validation';

-- ══════════════════════════════════════════════════════════════════════════
-- 2. consent_logs — Traçabilité RGPD des consentements
-- Règle structure.md : RÈGLE 9 — consentements tracés avec version+timestamp
-- ══════════════════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS `consent_logs` (
  `id`               INT(11)      NOT NULL AUTO_INCREMENT,
  `user_id`          INT(11)      NOT NULL,
  `consent_type`     ENUM(
    'terms_of_service',
    'privacy_policy',
    'data_processing',
    'authorities_cooperation',
    'identity_certification'
  ) NOT NULL,
  `consent_version`  VARCHAR(20)  NOT NULL COMMENT 'Version du document (ex: v2.1)',
  `consented`        TINYINT(1)   NOT NULL DEFAULT 1 COMMENT '1=accepté, 0=refusé/retiré',
  `ip_address`       VARCHAR(45)  NOT NULL,
  `user_agent`       VARCHAR(500) DEFAULT NULL,
  `document_hash`    VARCHAR(64)  DEFAULT NULL COMMENT 'Hash SHA-256 du contenu du document au moment du consentement',
  `created_at`       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_consent_user` (`user_id`),
  KEY `idx_consent_type` (`consent_type`, `consented`),
  CONSTRAINT `fk_consent_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Journal immuable des consentements RGPD — INSERT ONLY';

-- ══════════════════════════════════════════════════════════════════════════
-- 3. security_alerts — Alertes de sécurité et anomalies
-- Règle structure.md : RÈGLE 12 — toute connexion Ghost Admin → alerte
-- ══════════════════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS `security_alerts` (
  `id`              INT(11)      NOT NULL AUTO_INCREMENT,
  `alert_type`      ENUM(
    'brute_force_detected',
    'account_locked',
    'suspicious_ip',
    'multiple_accounts_same_phone',
    'ghost_admin_login',
    'api_key_abuse',
    'unauthorized_access_attempt',
    'backup_failure',
    'unusual_activity'
  ) NOT NULL,
  `severity`        ENUM('low','medium','high','critical') NOT NULL DEFAULT 'medium',
  `user_id`         INT(11)      DEFAULT NULL COMMENT 'Utilisateur concerné (si identifié)',
  `ip_address`      VARCHAR(45)  DEFAULT NULL,
  `description`     TEXT         NOT NULL,
  `metadata`        JSON         DEFAULT NULL COMMENT 'Données supplémentaires (tentatives, endpoints...)',
  `is_resolved`     TINYINT(1)   NOT NULL DEFAULT 0,
  `resolved_by`     INT(11)      DEFAULT NULL,
  `resolved_at`     DATETIME     DEFAULT NULL,
  `resolution_note` TEXT         DEFAULT NULL,
  `created_at`      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_alert_type` (`alert_type`, `is_resolved`),
  KEY `idx_alert_severity` (`severity`),
  KEY `idx_alert_user` (`user_id`),
  CONSTRAINT `fk_alert_user`     FOREIGN KEY (`user_id`)    REFERENCES `users` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_alert_resolver` FOREIGN KEY (`resolved_by`) REFERENCES `users` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Alertes de sécurité — INSERT ONLY pour les nouvelles alertes';

-- ══════════════════════════════════════════════════════════════════════════
-- 4. email_verifications — Tokens de vérification d'email
-- Priorité haute HANDOVER : champ is_verified non activé à l'inscription
-- ══════════════════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS `email_verifications` (
  `id`         INT(11)      NOT NULL AUTO_INCREMENT,
  `user_id`    INT(11)      NOT NULL,
  `token`      VARCHAR(255) NOT NULL COMMENT 'Token URL-safe 48 bytes',
  `expires_at` DATETIME     NOT NULL COMMENT 'Expiration : 24h après création',
  `is_used`    TINYINT(1)   NOT NULL DEFAULT 0,
  `used_at`    DATETIME     DEFAULT NULL,
  `created_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_email_token` (`token`),
  KEY `fk_email_verif_user` (`user_id`),
  CONSTRAINT `fk_email_verif_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Tokens de vérification d email à l inscription';

-- ══════════════════════════════════════════════════════════════════════════
-- Index supplémentaires sur les tables existantes
-- ══════════════════════════════════════════════════════════════════════════

-- Anti-double inscription par téléphone (RÈGLE 7 skills : 1 tél = 1 compte)
-- NOTE : ajouter uniquement si phone n'a pas déjà un index unique
ALTER TABLE `users`
  ADD UNIQUE INDEX IF NOT EXISTS `uq_users_phone` (`phone`)
  COMMENT 'Un numéro de téléphone = UN seul compte tous rôles confondus';

-- Index sur search_logs pour les stats dashboard
ALTER TABLE `search_logs`
  ADD INDEX IF NOT EXISTS `idx_search_created` (`created_at`);

-- Index sur stock_alerts pour les requêtes d'alertes non lues
ALTER TABLE `stock_alerts`
  ADD INDEX IF NOT EXISTS `idx_alerts_unread` (`is_read`, `created_at`);

-- ══════════════════════════════════════════════════════════════════════════
-- Vérification post-migration
-- ══════════════════════════════════════════════════════════════════════════

SELECT
  'user_identities'     AS table_name, COUNT(*) AS records FROM `user_identities`
UNION ALL
SELECT 'consent_logs',    COUNT(*) FROM `consent_logs`
UNION ALL
SELECT 'security_alerts', COUNT(*) FROM `security_alerts`
UNION ALL
SELECT 'email_verifications', COUNT(*) FROM `email_verifications`;

-- Si tout est OK, vous devriez voir 4 lignes avec 0 enregistrement chacune.
-- Les nouvelles tables sont prêtes pour la phase 2 du développement.
