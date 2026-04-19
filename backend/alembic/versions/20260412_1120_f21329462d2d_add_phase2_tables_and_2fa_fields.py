"""add_phase2_tables_and_2fa_fields

Revision ID: f21329462d2d
Revises: 001_initial
Create Date: 2026-04-12

CONTENU : Seulement ce qui manque réellement en base :
  - 3 nouvelles tables : user_identities, consent_logs, security_alerts
  - 5 nouveaux champs sur users : email_verification_token,
    email_verification_expires, two_fa_enabled, totp_secret, totp_backup_codes
Tout le reste (index, FK existants, commentaires) est ignoré volontairement
pour éviter les conflits MySQL avec les contraintes existantes.
"""
from alembic import op
import sqlalchemy as sa

revision = 'f21329462d2d'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 5 nouveaux champs sur users ───────────────────────────────────────
    op.add_column('users', sa.Column(
        'email_verification_token', sa.String(255), nullable=True))
    op.add_column('users', sa.Column(
        'email_verification_expires', sa.DateTime(), nullable=True))
    op.add_column('users', sa.Column(
        'two_fa_enabled', sa.Boolean(), nullable=False, server_default='0'))
    op.add_column('users', sa.Column(
        'totp_secret', sa.String(255), nullable=True))
    op.add_column('users', sa.Column(
        'totp_backup_codes', sa.Text(), nullable=True))

    # ── Nouvelle table : user_identities (KYC) ────────────────────────────
    op.create_table(
        'user_identities',
        sa.Column('id',             sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',        sa.BigInteger(), nullable=False),
        sa.Column('type_piece',     sa.Enum('cni', 'passeport', 'sejour',
                                             name='identitytype'), nullable=False),
        sa.Column('piece_hash',     sa.String(255), nullable=False),
        sa.Column('date_naissance', sa.DateTime(),  nullable=False),
        sa.Column('nom_piece',      sa.String(200), nullable=False),
        sa.Column('prenom_piece',   sa.String(200), nullable=False),
        sa.Column('kyc_statut',     sa.Enum('en_attente', 'valide', 'rejete',
                                             name='kycstatut'),
                                    nullable=False, server_default='en_attente'),
        sa.Column('kyc_valide_par', sa.BigInteger(), nullable=True),
        sa.Column('kyc_valide_le',  sa.DateTime(),   nullable=True),
        sa.Column('kyc_remarques',  sa.Text(),       nullable=True),
        sa.Column('created_at',     sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id',    name='uq_user_identity_user_id'),
        sa.UniqueConstraint('piece_hash', name='uq_user_identity_piece_hash'),
        sa.ForeignKeyConstraint(['user_id'],        ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['kyc_valide_par'], ['users.id'], ondelete='SET NULL'),
    )

    # ── Nouvelle table : consent_logs (RGPD) ──────────────────────────────
    op.create_table(
        'consent_logs',
        sa.Column('id',                sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id',           sa.BigInteger(), nullable=False),
        sa.Column('type_consentement', sa.String(100),  nullable=False),
        sa.Column('version_document',  sa.String(20),   nullable=False),
        sa.Column('accepte',           sa.Boolean(),    nullable=False),
        sa.Column('ip_address',        sa.String(45),   nullable=True),
        sa.Column('user_agent',        sa.Text(),       nullable=True),
        sa.Column('created_at',        sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_consent_logs_user_id', 'consent_logs', ['user_id'])

    # ── Nouvelle table : security_alerts (détection fraude) ───────────────
    op.create_table(
        'security_alerts',
        sa.Column('id',               sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('type_alerte',      sa.String(100),  nullable=False),
        sa.Column('description',      sa.Text(),       nullable=False),
        sa.Column('ip_address',       sa.String(45),   nullable=True),
        sa.Column('user_id',          sa.BigInteger(), nullable=True),
        sa.Column('donnees_contexte', sa.JSON(),       nullable=True),
        sa.Column('statut',           sa.Enum('nouvelle', 'en_traitement',
                                               'resolue', 'faux_positif',
                                               name='alertstatut'),
                                      nullable=False, server_default='nouvelle'),
        sa.Column('traite_par',       sa.BigInteger(), nullable=True),
        sa.Column('created_at',       sa.DateTime(),   nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'],    ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['traite_par'], ['users.id'], ondelete='SET NULL'),
    )
    op.create_index('ix_security_alerts_statut',  'security_alerts', ['statut'])
    op.create_index('ix_security_alerts_created', 'security_alerts', ['created_at'])


def downgrade() -> None:
    op.drop_index('ix_security_alerts_created', 'security_alerts')
    op.drop_index('ix_security_alerts_statut',  'security_alerts')
    op.drop_table('security_alerts')
    op.drop_index('ix_consent_logs_user_id', 'consent_logs')
    op.drop_table('consent_logs')
    op.drop_table('user_identities')
    op.drop_column('users', 'totp_backup_codes')
    op.drop_column('users', 'totp_secret')
    op.drop_column('users', 'two_fa_enabled')
    op.drop_column('users', 'email_verification_expires')
    op.drop_column('users', 'email_verification_token')