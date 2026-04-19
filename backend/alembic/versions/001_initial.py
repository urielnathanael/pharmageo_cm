"""Migration initiale — toutes les tables PharmaGeo CM

Revision ID: 001_initial
Revises:
Create Date: 2026-04-11 10:00:00.000000

Inclut les 14 tables existantes + 3 nouvelles :
  - user_identities  (KYC patient — TÂCHE E)
  - consent_logs     (consentements RGPD — TÂCHE E)
  - security_alerts  (détection fraude — TÂCHE E)
"""

from alembic import op
import sqlalchemy as sa

revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── users ─────────────────────────────────────────────────────────────────
    op.create_table(
        'users',
        sa.Column('id',                  sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('email',               sa.String(255), nullable=False),
        sa.Column('password_hash',       sa.String(255), nullable=False),
        sa.Column('first_name',          sa.String(100), nullable=False),
        sa.Column('last_name',           sa.String(100), nullable=False),
        sa.Column('phone',               sa.String(20),  nullable=True),
        sa.Column('role',                sa.Enum('super_admin','admin','pharmacien','patient',
                                                  name='userrole'), nullable=False, server_default='patient'),
        sa.Column('is_active',           sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('is_blacklisted',      sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('blacklist_reason',    sa.Text(),    nullable=True),
        sa.Column('blacklisted_at',      sa.DateTime(), nullable=True),
        sa.Column('blacklisted_by',      sa.BigInteger(), nullable=True),
        sa.Column('is_verified',         sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('avatar_url',          sa.String(500), nullable=True),
        sa.Column('device_push_token',   sa.String(500), nullable=True),
        # Auth / Sécurité
        sa.Column('accepted_terms_at',   sa.DateTime(), nullable=True),
        sa.Column('last_login_at',       sa.DateTime(), nullable=True),
        sa.Column('last_login_ip',       sa.String(45), nullable=True),
        sa.Column('login_count',         sa.Integer(),  nullable=False, server_default='0'),
        sa.Column('failed_login_count',  sa.Integer(),  nullable=False, server_default='0'),
        sa.Column('locked_until',        sa.DateTime(), nullable=True),
        # Validation email (TÂCHE C)
        sa.Column('email_verification_token',    sa.String(255), nullable=True),
        sa.Column('email_verification_expires',  sa.DateTime(),  nullable=True),
        # 2FA (TÂCHE H)
        sa.Column('two_fa_enabled',      sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('totp_secret',         sa.String(255), nullable=True, comment='Chiffré AES-256'),
        sa.Column('totp_backup_codes',   sa.Text(),    nullable=True,  comment='JSON array codes secours hachés'),
        # Timestamps
        sa.Column('created_at',          sa.DateTime(), nullable=False),
        sa.Column('updated_at',          sa.DateTime(), nullable=True),
        sa.Column('deleted_at',          sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email', name='uq_users_email'),
        sa.UniqueConstraint('phone', name='uq_users_phone'),
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_role',  'users', ['role'])

    # ── pharmacies ────────────────────────────────────────────────────────────
    op.create_table(
        'pharmacies',
        sa.Column('id',                   sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('name',                 sa.String(255), nullable=False),
        sa.Column('address',              sa.Text(),      nullable=True),
        sa.Column('latitude',             sa.Numeric(10, 8), nullable=False),
        sa.Column('longitude',            sa.Numeric(11, 8), nullable=False),
        sa.Column('phone',                sa.String(20),  nullable=True),
        sa.Column('whatsapp_number',      sa.String(20),  nullable=True),
        sa.Column('owner_user_id',        sa.BigInteger(), nullable=True),
        sa.Column('is_active',            sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('licence_document_path',sa.String(500), nullable=True),
        sa.Column('verification_status',  sa.Enum('pending','verified','rejected',
                                                    name='verificationstatus'),
                                          nullable=False, server_default='pending'),
        sa.Column('verified_by',          sa.BigInteger(), nullable=True),
        sa.Column('verified_at',          sa.DateTime(),   nullable=True),
        sa.Column('reliability_score',    sa.Numeric(3, 2), nullable=False, server_default='1.00'),
        sa.Column('report_count',         sa.Integer(),    nullable=False, server_default='0'),
        sa.Column('created_at',           sa.DateTime(),   nullable=False),
        sa.Column('updated_at',           sa.DateTime(),   nullable=True),
        sa.Column('deleted_at',           sa.DateTime(),   nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['owner_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['verified_by'],   ['users.id'], ondelete='SET NULL'),
    )

    # ── medications ───────────────────────────────────────────────────────────
    op.create_table(
        'medications',
        sa.Column('id',                   sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('name',                 sa.String(255), nullable=False),
        sa.Column('dci',                  sa.String(255), nullable=True),
        sa.Column('aliases',              sa.Text(),      nullable=True),
        sa.Column('category',             sa.String(100), nullable=True),
        sa.Column('description',          sa.Text(),      nullable=True),
        sa.Column('requires_prescription',sa.Boolean(),   nullable=False, server_default='0'),
        sa.Column('controlled_substance', sa.Boolean(),   nullable=False, server_default='0'),
        sa.Column('created_at',           sa.DateTime(),  nullable=False),
        sa.Column('deleted_at',           sa.DateTime(),  nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )

    # ── pharmacy_stocks ───────────────────────────────────────────────────────
    op.create_table(
        'pharmacy_stocks',
        sa.Column('id',              sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('pharmacy_id',     sa.BigInteger(), nullable=False),
        sa.Column('medication_id',   sa.BigInteger(), nullable=False),
        sa.Column('quantity',        sa.Integer(),    nullable=False, server_default='0'),
        sa.Column('price_fcfa',      sa.Integer(),    nullable=False),
        sa.Column('threshold_alert', sa.Integer(),    nullable=False, server_default='10'),
        sa.Column('updated_at',      sa.DateTime(),   nullable=False),
        sa.Column('deleted_at',      sa.DateTime(),   nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('pharmacy_id', 'medication_id', name='uq_pharmacy_medication'),
        sa.ForeignKeyConstraint(['pharmacy_id'],   ['pharmacies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['medication_id'], ['medications.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_stocks_stock_gt0', 'pharmacy_stocks',
                    ['pharmacy_id', 'medication_id'],
                    postgresql_where=sa.text('quantity > 0'))

    # ── refresh_tokens ────────────────────────────────────────────────────────
    op.create_table(
        'refresh_tokens',
        sa.Column('id',          sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',     sa.BigInteger(), nullable=False),
        sa.Column('token',       sa.String(500),  nullable=False),
        sa.Column('is_revoked',  sa.Boolean(),    nullable=False, server_default='0'),
        sa.Column('expires_at',  sa.DateTime(),   nullable=False),
        sa.Column('ip_address',  sa.String(45),   nullable=True),
        sa.Column('created_at',  sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )

    # ── password_reset_tokens ─────────────────────────────────────────────────
    op.create_table(
        'password_reset_tokens',
        sa.Column('id',         sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',    sa.BigInteger(), nullable=False),
        sa.Column('token',      sa.String(255),  nullable=False),
        sa.Column('expires_at', sa.DateTime(),   nullable=False),
        sa.Column('is_used',    sa.Boolean(),    nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )

    # ── audit_logs ────────────────────────────────────────────────────────────
    op.create_table(
        'audit_logs',
        sa.Column('id',            sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',       sa.BigInteger(), nullable=True),
        sa.Column('user_email',    sa.String(255),  nullable=True),
        sa.Column('user_role',     sa.String(50),   nullable=True),
        sa.Column('action',        sa.String(100),  nullable=False),
        sa.Column('table_name',    sa.String(100),  nullable=True),
        sa.Column('record_id',     sa.BigInteger(), nullable=True),
        sa.Column('old_value',     sa.JSON(),       nullable=True),
        sa.Column('new_value',     sa.JSON(),       nullable=True),
        sa.Column('description',   sa.Text(),       nullable=True),
        sa.Column('ip_address',    sa.String(45),   nullable=True),
        sa.Column('user_agent',    sa.Text(),       nullable=True),
        sa.Column('session_id',    sa.String(255),  nullable=True),
        sa.Column('created_at',    sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
    )
    op.create_index('ix_audit_logs_action',     'audit_logs', ['action'])
    op.create_index('ix_audit_logs_created_at', 'audit_logs', ['created_at'])

    # ── connection_logs ───────────────────────────────────────────────────────
    op.create_table(
        'connection_logs',
        sa.Column('id',             sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',        sa.BigInteger(), nullable=True),
        sa.Column('user_email',     sa.String(255),  nullable=True),
        sa.Column('event_type',     sa.Enum('login_success','login_failed','logout',
                                             'token_refresh','password_reset_request',
                                             'password_reset_success','account_locked',
                                             'account_unlocked',
                                             name='connectioneventtype'),
                                    nullable=False),
        sa.Column('ip_address',     sa.String(45),  nullable=True),
        sa.Column('user_agent',     sa.Text(),      nullable=True),
        sa.Column('device_type',    sa.String(50),  nullable=True),
        sa.Column('location_city',  sa.String(100), nullable=True),
        sa.Column('failure_reason', sa.String(100), nullable=True),
        sa.Column('created_at',     sa.DateTime(),  nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
    )

    # ── stock_alerts ──────────────────────────────────────────────────────────
    op.create_table(
        'stock_alerts',
        sa.Column('id',           sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('pharmacy_id',  sa.BigInteger(), nullable=False),
        sa.Column('stock_id',     sa.BigInteger(), nullable=False),
        sa.Column('alert_type',   sa.Enum('low_stock','out_of_stock','restocked',
                                           name='alerttype'), nullable=False),
        sa.Column('message',      sa.Text(),      nullable=True),
        sa.Column('is_read',      sa.Boolean(),   nullable=False, server_default='0'),
        sa.Column('created_at',   sa.DateTime(),  nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['pharmacy_id'], ['pharmacies.id'],    ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['stock_id'],    ['pharmacy_stocks.id'], ondelete='CASCADE'),
    )

    # ── search_logs ───────────────────────────────────────────────────────────
    op.create_table(
        'search_logs',
        sa.Column('id',               sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',          sa.BigInteger(), nullable=True),
        sa.Column('query',            sa.String(255),  nullable=False),
        sa.Column('latitude',         sa.Numeric(10, 8), nullable=True),
        sa.Column('longitude',        sa.Numeric(11, 8), nullable=True),
        sa.Column('results_count',    sa.Integer(),    nullable=False, server_default='0'),
        sa.Column('response_time_ms', sa.Integer(),    nullable=True),
        sa.Column('created_at',       sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
    )

    # ── pharmacy_api_keys ─────────────────────────────────────────────────────
    op.create_table(
        'pharmacy_api_keys',
        sa.Column('id',              sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('pharmacy_id',     sa.BigInteger(), nullable=False),
        sa.Column('api_key',         sa.String(100),  nullable=False),
        sa.Column('api_secret_hash', sa.String(255),  nullable=False),
        sa.Column('webhook_url',     sa.String(500),  nullable=True),
        sa.Column('is_active',       sa.Boolean(),    nullable=False, server_default='1'),
        sa.Column('last_used_at',    sa.DateTime(),   nullable=True),
        sa.Column('created_at',      sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('api_key', name='uq_pharmacy_api_key'),
        sa.ForeignKeyConstraint(['pharmacy_id'], ['pharmacies.id'], ondelete='CASCADE'),
    )

    # ── traffic_logs ──────────────────────────────────────────────────────────
    op.create_table(
        'traffic_logs',
        sa.Column('id',                    sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',               sa.BigInteger(), nullable=True),
        sa.Column('origin_lat',            sa.Numeric(10, 8), nullable=False),
        sa.Column('origin_lng',            sa.Numeric(11, 8), nullable=False),
        sa.Column('dest_lat',              sa.Numeric(10, 8), nullable=False),
        sa.Column('dest_lng',              sa.Numeric(11, 8), nullable=False),
        sa.Column('pharmacy_id',           sa.BigInteger(), nullable=True),
        sa.Column('distance_meters',       sa.Integer(),    nullable=True),
        sa.Column('duration_seconds',      sa.Integer(),    nullable=True),
        sa.Column('traffic_delay_seconds', sa.Integer(),    nullable=True),
        sa.Column('traffic_level',         sa.String(20),   nullable=True),
        sa.Column('used_fallback',         sa.Boolean(),    nullable=False, server_default='0'),
        sa.Column('created_at',            sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'],    ['users.id'],       ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['pharmacy_id'],['pharmacies.id'],  ondelete='SET NULL'),
    )

    # ── prescriptions ─────────────────────────────────────────────────────────
    op.create_table(
        'prescriptions',
        sa.Column('id',             sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',        sa.BigInteger(), nullable=False),
        sa.Column('file_path',      sa.String(500),  nullable=False),
        sa.Column('status',         sa.Enum('uploaded','validated','rejected',
                                             name='prescriptionstatus'), nullable=False,
                                    server_default='uploaded'),
        sa.Column('notes',          sa.Text(),       nullable=True),
        sa.Column('created_at',     sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )

    # ── data_error_reports ────────────────────────────────────────────────────
    op.create_table(
        'data_error_reports',
        sa.Column('id',           sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',      sa.BigInteger(), nullable=True),
        sa.Column('pharmacy_id',  sa.BigInteger(), nullable=True),
        sa.Column('error_type',   sa.Enum('wrong_stock','wrong_location','wrong_hours',
                                           'closed_pharmacy','other', name='errortype'),
                                  nullable=False),
        sa.Column('description',  sa.Text(),      nullable=True),
        sa.Column('status',       sa.Enum('open','in_progress','resolved','dismissed',
                                           name='reportstatus'), nullable=False,
                                  server_default='open'),
        sa.Column('created_at',   sa.DateTime(),  nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'],     ['users.id'],       ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['pharmacy_id'], ['pharmacies.id'],  ondelete='SET NULL'),
    )

    # ────────────────────────────────────────────────────────────────────────
    # NOUVELLES TABLES — Phase 2 (TÂCHE E du HANDOVER)
    # ────────────────────────────────────────────────────────────────────────

    # ── user_identities (KYC patient) ─────────────────────────────────────────
    op.create_table(
        'user_identities',
        sa.Column('id',             sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',        sa.BigInteger(), nullable=False, unique=True),
        sa.Column('type_piece',     sa.Enum('cni','passeport','sejour',
                                             name='identitytype'), nullable=False),
        sa.Column('piece_hash',     sa.String(255),  nullable=False,
                  comment='SHA-256+sel — non réversible'),
        sa.Column('date_naissance', sa.Date(),       nullable=False),
        sa.Column('nom_piece',      sa.String(200),  nullable=False),
        sa.Column('prenom_piece',   sa.String(200),  nullable=False),
        sa.Column('kyc_statut',     sa.Enum('en_attente','valide','rejete',
                                             name='kycstatut'),
                                    nullable=False, server_default='en_attente'),
        sa.Column('kyc_valide_par', sa.BigInteger(), nullable=True),
        sa.Column('kyc_valide_le',  sa.DateTime(),   nullable=True),
        sa.Column('kyc_remarques',  sa.Text(),       nullable=True),
        sa.Column('created_at',     sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id',   name='uq_user_identity_user_id'),
        sa.UniqueConstraint('piece_hash',name='uq_user_identity_piece_hash'),
        sa.ForeignKeyConstraint(['user_id'],        ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['kyc_valide_par'], ['users.id'], ondelete='SET NULL'),
    )

    # ── consent_logs (piste d'audit RGPD) ────────────────────────────────────
    op.create_table(
        'consent_logs',
        sa.Column('id',                 sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',            sa.BigInteger(), nullable=False),
        sa.Column('type_consentement',  sa.String(100),  nullable=False,
                  comment='cgu | confidentialite | autorites | notifications'),
        sa.Column('version_document',   sa.String(20),   nullable=False,
                  comment="Version du document: '1.0', '1.1'..."),
        sa.Column('accepte',            sa.Boolean(),    nullable=False),
        sa.Column('ip_address',         sa.String(45),   nullable=True),
        sa.Column('user_agent',         sa.Text(),       nullable=True),
        sa.Column('created_at',         sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_consent_logs_user_id', 'consent_logs', ['user_id'])

    # ── security_alerts (détection fraude et anomalies) ───────────────────────
    op.create_table(
        'security_alerts',
        sa.Column('id',               sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('type_alerte',      sa.String(100),  nullable=False,
                  comment='double_inscription | bruteforce | anomalie_api | autre'),
        sa.Column('description',      sa.Text(),       nullable=False),
        sa.Column('ip_address',       sa.String(45),   nullable=True),
        sa.Column('user_id',          sa.BigInteger(), nullable=True),
        sa.Column('donnees_contexte', sa.JSON(),       nullable=True),
        sa.Column('statut',           sa.Enum('nouvelle','en_traitement','resolue','faux_positif',
                                               name='alertstatut'),
                                      nullable=False, server_default='nouvelle'),
        sa.Column('traite_par',       sa.BigInteger(), nullable=True),
        sa.Column('created_at',       sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'],    ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['traite_par'], ['users.id'], ondelete='SET NULL'),
    )
    op.create_index('ix_security_alerts_statut',   'security_alerts', ['statut'])
    op.create_index('ix_security_alerts_created',  'security_alerts', ['created_at'])


def downgrade() -> None:
    """Rollback complet — ordre inverse des FK."""
    op.drop_table('security_alerts')
    op.drop_table('consent_logs')
    op.drop_table('user_identities')
    op.drop_table('data_error_reports')
    op.drop_table('prescriptions')
    op.drop_table('traffic_logs')
    op.drop_table('pharmacy_api_keys')
    op.drop_table('search_logs')
    op.drop_table('stock_alerts')
    op.drop_table('connection_logs')
    op.drop_table('audit_logs')
    op.drop_table('password_reset_tokens')
    op.drop_table('refresh_tokens')
    op.drop_table('pharmacy_stocks')
    op.drop_table('medications')
    op.drop_table('pharmacies')
    op.drop_table('users')
