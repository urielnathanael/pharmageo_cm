# ============================================================
# PharmaGeo CM — Modèles SQLAlchemy : Pharmacy, Stock,
#   Medication, AuditLog, ConnectionLog, RefreshToken,
#   PasswordResetToken, StockAlert, SearchLog,
#   DataErrorReport, Prescription
# Fichier    : backend/app/models/ (tous les modèles)
# Auteur     : Nathanael Ketsiam
# Version    : 1.0 | Avril 2026
# ============================================================

import enum
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import (
    Boolean, DateTime, Enum, ForeignKey, Integer,
    JSON, Numeric, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# ════════════════════════════════════════════════════════════════════════════
# pharmacy.py
# ════════════════════════════════════════════════════════════════════════════

class VerificationStatus(str, enum.Enum):
    PENDING  = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class Pharmacy(Base):
    __tablename__ = "pharmacies"

    id:                    Mapped[int]           = mapped_column(Integer, primary_key=True, autoincrement=True)
    name:                  Mapped[str]           = mapped_column(String(255),  nullable=False)
    address:               Mapped[str | None]    = mapped_column(Text,         nullable=True)
    latitude:              Mapped[float]         = mapped_column(Numeric(10, 8), nullable=False)
    longitude:             Mapped[float]         = mapped_column(Numeric(11, 8), nullable=False)
    phone:                 Mapped[str | None]    = mapped_column(String(20),   nullable=True)
    whatsapp_number:       Mapped[str | None]    = mapped_column(String(20),   nullable=True)
    owner_user_id:         Mapped[int | None]    = mapped_column(
                               Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
                           )
    is_active:             Mapped[bool]          = mapped_column(Boolean, nullable=False, default=True)
    licence_document_path: Mapped[str | None]    = mapped_column(String(500),  nullable=True)
    verification_status:   Mapped[VerificationStatus] = mapped_column(
                               Enum(VerificationStatus, values_callable=lambda e: [m.value for m in e]),
                               nullable=False, default=VerificationStatus.PENDING
                           )
    verified_by:           Mapped[int | None]    = mapped_column(
                               Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
                           )
    verified_at:           Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    reliability_score:     Mapped[float]         = mapped_column(Numeric(3, 2), nullable=False, default=1.00)
    report_count:          Mapped[int]           = mapped_column(Integer, nullable=False, default=0)
    created_at:            Mapped[datetime]      = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at:            Mapped[datetime|None] = mapped_column(DateTime, nullable=True,  onupdate=lambda: datetime.now(timezone.utc))
    deleted_at:            Mapped[datetime|None] = mapped_column(DateTime, nullable=True)

    # Relations
    owner:  Mapped[Optional["User"]]              = relationship("User", back_populates="pharmacies", foreign_keys=[owner_user_id])
    stocks: Mapped[list["PharmacyStock"]]          = relationship("PharmacyStock", back_populates="pharmacy", cascade="all, delete-orphan")
    alerts: Mapped[list["StockAlert"]]             = relationship("StockAlert", back_populates="pharmacy")
    api_keys: Mapped[list["PharmacyAPIKey"]]       = relationship("PharmacyAPIKey", back_populates="pharmacy", cascade="all, delete-orphan")

    def soft_delete(self) -> None:
        self.deleted_at = datetime.now(timezone.utc)
        self.is_active  = False

    def __repr__(self) -> str:
        return f"<Pharmacy id={self.id} name={self.name}>"


# ════════════════════════════════════════════════════════════════════════════
# medication.py
# ════════════════════════════════════════════════════════════════════════════

class Medication(Base):
    __tablename__ = "medications"

    id:                    Mapped[int]           = mapped_column(Integer, primary_key=True, autoincrement=True)
    name:                  Mapped[str]           = mapped_column(String(255), nullable=False)
    dci:                   Mapped[str | None]    = mapped_column(String(255), nullable=True)
    aliases:               Mapped[str | None]    = mapped_column(Text,        nullable=True,  comment='JSON array')
    category:              Mapped[str | None]    = mapped_column(String(100), nullable=True)
    description:           Mapped[str | None]    = mapped_column(Text,        nullable=True)
    requires_prescription: Mapped[bool]          = mapped_column(Boolean, nullable=False, default=False)
    controlled_substance:  Mapped[bool]          = mapped_column(Boolean, nullable=False, default=False)
    created_at:            Mapped[datetime]      = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    deleted_at:            Mapped[datetime|None] = mapped_column(DateTime, nullable=True)

    stocks: Mapped[list["PharmacyStock"]] = relationship("PharmacyStock", back_populates="medication")

    def soft_delete(self) -> None:
        self.deleted_at = datetime.now(timezone.utc)

    def __repr__(self) -> str:
        return f"<Medication id={self.id} name={self.name}>"


# ════════════════════════════════════════════════════════════════════════════
# pharmacy_stock.py
# ════════════════════════════════════════════════════════════════════════════

class PharmacyStock(Base):
    __tablename__ = "pharmacy_stocks"
    __table_args__ = (
        UniqueConstraint("pharmacy_id", "medication_id", name="uq_pharmacy_medication"),
    )

    id:              Mapped[int]           = mapped_column(Integer, primary_key=True, autoincrement=True)
    pharmacy_id:     Mapped[int]           = mapped_column(Integer, ForeignKey("pharmacies.id",  ondelete="CASCADE"), nullable=False)
    medication_id:   Mapped[int]           = mapped_column(Integer, ForeignKey("medications.id", ondelete="CASCADE"), nullable=False)
    quantity:        Mapped[int]           = mapped_column(Integer, nullable=False, default=0)
    price_fcfa:      Mapped[int]           = mapped_column(Integer, nullable=False, comment="FCFA entier — JAMAIS Float")
    threshold_alert: Mapped[int]           = mapped_column(Integer, nullable=False, default=10)
    updated_at:      Mapped[datetime]      = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    deleted_at:      Mapped[datetime|None] = mapped_column(DateTime, nullable=True)

    pharmacy:   Mapped["Pharmacy"]   = relationship("Pharmacy",   back_populates="stocks")
    medication: Mapped["Medication"] = relationship("Medication", back_populates="stocks")

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.threshold_alert

    @property
    def is_out_of_stock(self) -> bool:
        return self.quantity == 0

    def soft_delete(self) -> None:
        self.deleted_at = datetime.now(timezone.utc)

    def __repr__(self) -> str:
        return f"<PharmacyStock pharmacy={self.pharmacy_id} med={self.medication_id} qty={self.quantity}>"


# ════════════════════════════════════════════════════════════════════════════
# audit_log.py
# ════════════════════════════════════════════════════════════════════════════

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id:          Mapped[int]           = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:     Mapped[int | None]    = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    user_email:  Mapped[str | None]    = mapped_column(String(255), nullable=True)
    user_role:   Mapped[str | None]    = mapped_column(String(50),  nullable=True)
    action:      Mapped[str]           = mapped_column(String(100), nullable=False)
    table_name:  Mapped[str | None]    = mapped_column(String(100), nullable=True)
    record_id:   Mapped[int | None]    = mapped_column(Integer,     nullable=True)
    old_value:   Mapped[dict | None]   = mapped_column(JSON,        nullable=True)
    new_value:   Mapped[dict | None]   = mapped_column(JSON,        nullable=True)
    description: Mapped[str | None]    = mapped_column(Text,        nullable=True)
    ip_address:  Mapped[str | None]    = mapped_column(String(45),  nullable=True)
    user_agent:  Mapped[str | None]    = mapped_column(String(500), nullable=True)
    session_id:  Mapped[str | None]    = mapped_column(String(255), nullable=True)
    created_at:  Mapped[datetime]      = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    # IMPORTANT : pas de deleted_at — les audit_logs sont IMMUABLES

    user: Mapped[Optional["User"]] = relationship("User", back_populates="audit_logs", foreign_keys=[user_id])

    def __repr__(self) -> str:
        return f"<AuditLog id={self.id} action={self.action} user={self.user_email}>"


# ════════════════════════════════════════════════════════════════════════════
# connection_log.py
# ════════════════════════════════════════════════════════════════════════════

class ConnectionEventType(str, enum.Enum):
    LOGIN_SUCCESS            = "login_success"
    LOGIN_FAILED             = "login_failed"
    LOGOUT                   = "logout"
    TOKEN_REFRESH            = "token_refresh"
    PASSWORD_RESET_REQUEST   = "password_reset_request"
    PASSWORD_RESET_SUCCESS   = "password_reset_success"
    ACCOUNT_LOCKED           = "account_locked"
    ACCOUNT_UNLOCKED         = "account_unlocked"


class ConnectionLog(Base):
    __tablename__ = "connection_logs"

    id:             Mapped[int]           = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:        Mapped[int | None]    = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    user_email:     Mapped[str | None]    = mapped_column(String(255), nullable=True)
    event_type:     Mapped[ConnectionEventType] = mapped_column(
                        Enum(ConnectionEventType, values_callable=lambda e: [m.value for m in e]),
                        nullable=False
                    )
    ip_address:     Mapped[str]           = mapped_column(String(45),  nullable=False)
    user_agent:     Mapped[str | None]    = mapped_column(String(500), nullable=True)
    device_type:    Mapped[str | None]    = mapped_column(String(50),  nullable=True)
    location_city:  Mapped[str | None]    = mapped_column(String(100), nullable=True)
    failure_reason: Mapped[str | None]    = mapped_column(String(255), nullable=True)
    created_at:     Mapped[datetime]      = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    user: Mapped[Optional["User"]] = relationship("User", back_populates="connection_logs")

    def __repr__(self) -> str:
        return f"<ConnectionLog id={self.id} event={self.event_type} user={self.user_email}>"


# ════════════════════════════════════════════════════════════════════════════
# refresh_token.py
# ════════════════════════════════════════════════════════════════════════════

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id:         Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:    Mapped[int]      = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token:      Mapped[str]      = mapped_column(String(500), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_revoked: Mapped[bool]     = mapped_column(Boolean, nullable=False, default=False)
    ip_address: Mapped[str|None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    user: Mapped["User"] = relationship("User", back_populates="refresh_tokens")

    @property
    def is_expired(self) -> bool:
        now = datetime.now(timezone.utc)
        exp = self.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        return now > exp

    @property
    def is_valid(self) -> bool:
        return not self.is_revoked and not self.is_expired

    def __repr__(self) -> str:
        return f"<RefreshToken id={self.id} user={self.user_id} revoked={self.is_revoked}>"


# ════════════════════════════════════════════════════════════════════════════
# password_reset_token.py
# ════════════════════════════════════════════════════════════════════════════

class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id:         Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:    Mapped[int]      = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token:      Mapped[str]      = mapped_column(String(255), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    is_used:    Mapped[bool]     = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    @property
    def is_expired(self) -> bool:
        now = datetime.now(timezone.utc)
        exp = self.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        return now > exp

    @property
    def is_valid(self) -> bool:
        return not self.is_used and not self.is_expired

    def __repr__(self) -> str:
        return f"<PasswordResetToken id={self.id} user={self.user_id} used={self.is_used}>"


# ════════════════════════════════════════════════════════════════════════════
# stock_alert.py
# ════════════════════════════════════════════════════════════════════════════

class AlertType(str, enum.Enum):
    LOW_STOCK   = "low_stock"
    OUT_OF_STOCK= "out_of_stock"
    RESTOCKED   = "restocked"


class StockAlert(Base):
    __tablename__ = "stock_alerts"

    id:           Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    pharmacy_id:  Mapped[int]      = mapped_column(Integer, ForeignKey("pharmacies.id",  ondelete="CASCADE"), nullable=False)
    medication_id:Mapped[int]      = mapped_column(Integer, ForeignKey("medications.id", ondelete="CASCADE"), nullable=False)
    alert_type:   Mapped[AlertType]= mapped_column(Enum(AlertType, values_callable=lambda e: [m.value for m in e]), nullable=False)
    message:      Mapped[str|None] = mapped_column(Text,    nullable=True)
    is_read:      Mapped[bool]     = mapped_column(Boolean, nullable=False, default=False)
    created_at:   Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    pharmacy:   Mapped["Pharmacy"]   = relationship("Pharmacy",   back_populates="alerts")
    medication: Mapped["Medication"] = relationship("Medication")

    def __repr__(self) -> str:
        return f"<StockAlert id={self.id} type={self.alert_type} pharmacy={self.pharmacy_id}>"


# ════════════════════════════════════════════════════════════════════════════
# search_log.py
# ════════════════════════════════════════════════════════════════════════════

class SearchLog(Base):
    __tablename__ = "search_logs"

    id:               Mapped[int]         = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:          Mapped[int|None]    = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    medication_query: Mapped[str|None]    = mapped_column(String(255), nullable=True)
    latitude:         Mapped[float|None]  = mapped_column(Numeric(10, 8), nullable=True)
    longitude:        Mapped[float|None]  = mapped_column(Numeric(11, 8), nullable=True)
    results_count:    Mapped[int]         = mapped_column(Integer, nullable=False, default=0)
    created_at:       Mapped[datetime]    = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    def __repr__(self) -> str:
        return f"<SearchLog id={self.id} query={self.medication_query}>"


# ════════════════════════════════════════════════════════════════════════════
# data_error_report.py
# ════════════════════════════════════════════════════════════════════════════

class ErrorType(str, enum.Enum):
    WRONG_STOCK          = "wrong_stock"
    WRONG_PRICE          = "wrong_price"
    PHARMACY_CLOSED      = "pharmacy_closed"
    WRONG_LOCATION       = "wrong_location"
    COUNTERFEIT_SUSPICION= "counterfeit_suspicion"
    OTHER                = "other"


class ReportStatus(str, enum.Enum):
    PENDING  = "pending"
    REVIEWED = "reviewed"
    RESOLVED = "resolved"


class DataErrorReport(Base):
    __tablename__ = "data_error_reports"

    id:               Mapped[int]          = mapped_column(Integer, primary_key=True, autoincrement=True)
    reporter_user_id: Mapped[int|None]     = mapped_column(Integer, ForeignKey("users.id",       ondelete="SET NULL"), nullable=True)
    pharmacy_id:      Mapped[int]          = mapped_column(Integer, ForeignKey("pharmacies.id",  ondelete="CASCADE"),  nullable=False)
    medication_id:    Mapped[int|None]     = mapped_column(Integer, ForeignKey("medications.id", ondelete="SET NULL"), nullable=True)
    error_type:       Mapped[ErrorType]    = mapped_column(Enum(ErrorType, values_callable=lambda e: [m.value for m in e]), nullable=False)
    description:      Mapped[str|None]     = mapped_column(Text,    nullable=True)
    status:           Mapped[ReportStatus] = mapped_column(Enum(ReportStatus, values_callable=lambda e: [m.value for m in e]), nullable=False, default=ReportStatus.PENDING)
    auto_flagged:     Mapped[bool]         = mapped_column(Boolean, nullable=False, default=False)
    created_at:       Mapped[datetime]     = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    def __repr__(self) -> str:
        return f"<DataErrorReport id={self.id} pharmacy={self.pharmacy_id} type={self.error_type}>"


# ════════════════════════════════════════════════════════════════════════════
# prescription.py
# ════════════════════════════════════════════════════════════════════════════

class PrescriptionStatus(str, enum.Enum):
    PENDING  = "pending"
    REVIEWED = "reviewed"


class Prescription(Base):
    __tablename__ = "prescriptions"

    id:         Mapped[int]                  = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:    Mapped[int]                  = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    image_path: Mapped[str|None]             = mapped_column(String(500), nullable=True)
    notes:      Mapped[str|None]             = mapped_column(Text,        nullable=True)
    status:     Mapped[PrescriptionStatus]   = mapped_column(
                    Enum(PrescriptionStatus, values_callable=lambda e: [m.value for m in e]),
                    nullable=False, default=PrescriptionStatus.PENDING
                )
    created_at: Mapped[datetime]             = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    deleted_at: Mapped[datetime|None]        = mapped_column(DateTime, nullable=True)

    def soft_delete(self) -> None:
        self.deleted_at = datetime.now(timezone.utc)

    def __repr__(self) -> str:
        return f"<Prescription id={self.id} user={self.user_id} status={self.status}>"


# ════════════════════════════════════════════════════════════════════════════
# pharmacy_api_key.py (NOUVEAU - Avril 2026)
# ════════════════════════════════════════════════════════════════════════════

class PharmacyAPIKey(Base):
    __tablename__ = "pharmacy_api_keys"

    id:              Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    pharmacy_id:     Mapped[int]      = mapped_column(Integer, ForeignKey("pharmacies.id", ondelete="CASCADE"), nullable=False)
    api_key:         Mapped[str]      = mapped_column(String(100), unique=True, nullable=False, comment="pk_live_xxx")
    api_secret_hash: Mapped[str]      = mapped_column(String(255), nullable=False, comment="SHA-256 hash")
    is_active:       Mapped[bool]     = mapped_column(Boolean, nullable=False, default=True)
    last_used_at:    Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    created_at:      Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    created_by:      Mapped[int|None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    revoked_at:      Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    revoked_by:      Mapped[int|None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    revoked_reason:  Mapped[str|None] = mapped_column(Text, nullable=True)

    pharmacy: Mapped["Pharmacy"] = relationship("Pharmacy", back_populates="api_keys")

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None

    @property
    def is_valid(self) -> bool:
        return self.is_active and not self.is_revoked

    def revoke(self, reason: str | None = None) -> None:
        from datetime import datetime, timezone
        self.is_active = False
        self.revoked_at = datetime.now(timezone.utc)
        self.revoked_reason = reason

    def __repr__(self) -> str:
        return f"<PharmacyAPIKey id={self.id} pharmacy={self.pharmacy_id} active={self.is_active}>"


# ════════════════════════════════════════════════════════════════════════════
# traffic_log.py (NOUVEAU - Avril 2026)
# ════════════════════════════════════════════════════════════════════════════

class TrafficLevel(str, enum.Enum):
    LIGHT    = "light"
    MODERATE = "moderate"
    HEAVY    = "heavy"
    SEVERE   = "severe"


class TravelMode(str, enum.Enum):
    DRIVING    = "driving"
    WALKING    = "walking"
    BICYCLING  = "bicycling"


class TrafficLog(Base):
    __tablename__ = "traffic_logs"

    id:             Mapped[int]          = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:        Mapped[int|None]     = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    origin_lat:     Mapped[float]        = mapped_column(Numeric(10, 8), nullable=False)
    origin_lng:     Mapped[float]        = mapped_column(Numeric(11, 8), nullable=False)
    dest_lat:       Mapped[float]        = mapped_column(Numeric(10, 8), nullable=False)
    dest_lng:       Mapped[float]        = mapped_column(Numeric(11, 8), nullable=False)
    pharmacy_id:    Mapped[int|None]     = mapped_column(Integer, ForeignKey("pharmacies.id", ondelete="SET NULL"), nullable=True)
    distance_km:    Mapped[float|None]   = mapped_column(Numeric(5, 2), nullable=True)
    duration_min:   Mapped[int|None]     = mapped_column(Integer, nullable=True)
    traffic_level:  Mapped[TrafficLevel|None] = mapped_column(
                        Enum(TrafficLevel, values_callable=lambda e: [m.value for m in e]),
                        nullable=True
                    )
    mode:           Mapped[TravelMode]   = mapped_column(
                        Enum(TravelMode, values_callable=lambda e: [m.value for m in e]),
                        nullable=False, default=TravelMode.DRIVING
                    )
    created_at:     Mapped[datetime]     = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    def __repr__(self) -> str:
        return f"<TrafficLog id={self.id} from=({self.origin_lat},{self.origin_lng}) traffic={self.traffic_level}>"


# ════════════════════════════════════════════════════════════════════════════
# user.py - DOIT ÊTRE À LA FIN car il référence Pharmacy
# ════════════════════════════════════════════════════════════════════════════

class UserRole(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    ADMIN       = "admin"
    PHARMACIEN  = "pharmacien"
    PATIENT     = "patient"


class User(Base):
    __tablename__ = "users"

    # ── Identité ──────────────────────────────────────────────────────────────
    id:                 Mapped[int]           = mapped_column(Integer, primary_key=True, autoincrement=True)
    email:              Mapped[str]           = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash:      Mapped[str]           = mapped_column(String(255), nullable=False)
    first_name:         Mapped[str]           = mapped_column(String(100), nullable=False)
    last_name:          Mapped[str]           = mapped_column(String(100), nullable=False)
    phone:              Mapped[str | None]    = mapped_column(String(20),  nullable=True)
    role:               Mapped[UserRole]      = mapped_column(
                            Enum(UserRole, values_callable=lambda e: [m.value for m in e]),
                            nullable=False,
                            default=UserRole.PATIENT,
                        )

    # ── Statuts ───────────────────────────────────────────────────────────────
    is_active:          Mapped[bool]          = mapped_column(Boolean, nullable=False, default=True)
    is_blacklisted:     Mapped[bool]          = mapped_column(Boolean, nullable=False, default=False)
    blacklist_reason:   Mapped[str | None]    = mapped_column(Text,       nullable=True)
    blacklisted_at:     Mapped[datetime|None] = mapped_column(DateTime,   nullable=True)
    blacklisted_by:     Mapped[int | None]    = mapped_column(
                            Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
                        )
    is_verified:        Mapped[bool]          = mapped_column(Boolean, nullable=False, default=False)
    avatar_url:          Mapped[str | None]    = mapped_column(String(500), nullable=True)
    device_push_token:   Mapped[str | None]    = mapped_column(String(500), nullable=True, comment="Token push Capacitor/Firebase")

    # ── Validation email (TÂCHE C — Handover) ─────────────────────────────────
    # Token généré à l'inscription, consommé lors du clic sur le lien de confirmation
    email_verification_token:   Mapped[str | None]    = mapped_column(String(255), nullable=True)
    email_verification_expires: Mapped[datetime|None] = mapped_column(DateTime,    nullable=True)

    # ── 2FA TOTP (TÂCHE H — Handover) ─────────────────────────────────────────
    # Obligatoire pour les admins et pharmaciens selon les règles du skill
    two_fa_enabled:    Mapped[bool]          = mapped_column(Boolean, nullable=False, default=False)
    totp_secret:       Mapped[str | None]    = mapped_column(String(255), nullable=True,
                                                              comment="Secret TOTP chiffré AES-256 — jamais en clair")
    totp_backup_codes: Mapped[str | None]    = mapped_column(Text, nullable=True,
                                                              comment="JSON array de codes de secours hachés bcrypt")

    # ── CGU & connexion ───────────────────────────────────────────────────────
    accepted_terms_at:  Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    last_login_at:      Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    last_login_ip:      Mapped[str | None]    = mapped_column(String(45), nullable=True)
    login_count:        Mapped[int]           = mapped_column(Integer, nullable=False, default=0)
    failed_login_count: Mapped[int]           = mapped_column(Integer, nullable=False, default=0)
    locked_until:       Mapped[datetime|None] = mapped_column(DateTime, nullable=True)

    # ── Timestamps ────────────────────────────────────────────────────────────
    created_at:         Mapped[datetime]      = mapped_column(
                            DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
                        )
    updated_at:         Mapped[datetime|None] = mapped_column(
                            DateTime, nullable=True, onupdate=lambda: datetime.now(timezone.utc)
                        )
    deleted_at:         Mapped[datetime|None] = mapped_column(DateTime, nullable=True)

    # ── Relations ─────────────────────────────────────────────────────────────
    pharmacies:         Mapped[list["Pharmacy"]]     = relationship(
                            "Pharmacy", back_populates="owner",
                            foreign_keys="Pharmacy.owner_user_id"
                        )
    refresh_tokens:     Mapped[list["RefreshToken"]] = relationship(
                            "RefreshToken", back_populates="user", cascade="all, delete-orphan"
                        )
    audit_logs:         Mapped[list["AuditLog"]]     = relationship(
                            "AuditLog", back_populates="user", foreign_keys="AuditLog.user_id"
                        )
    connection_logs:    Mapped[list["ConnectionLog"]]= relationship(
                            "ConnectionLog", back_populates="user"
                        )

    # ── Propriétés calculées ──────────────────────────────────────────────────
    @property
    def is_locked(self) -> bool:
        """True si le compte est verrouillé (brute-force)."""
        if self.locked_until is None:
            return False
        now = datetime.now(timezone.utc)
        lu  = self.locked_until
        # Normaliser en aware si stocké en naive (MySQL)
        if lu.tzinfo is None:
            from datetime import timezone as tz
            lu = lu.replace(tzinfo=tz.utc)
        return lu > now

    def soft_delete(self) -> None:
        """Soft delete avec désactivation."""
        self.deleted_at = datetime.now(timezone.utc)
        self.is_active = False

    def activate(self) -> None:
        """Active le compte."""
        self.is_active = True
        self.deleted_at = None

    def blacklist(self, reason: str, admin_user_id: int) -> None:
        """Met en liste noire."""
        self.is_blacklisted = True
        self.blacklist_reason = reason
        self.blacklisted_at = datetime.now(timezone.utc)
        self.blacklisted_by = admin_user_id

    def unblacklist(self) -> None:
        """Retire de la liste noire."""
        self.is_blacklisted = False
        self.blacklist_reason = None
        self.blacklisted_at = None
        self.blacklisted_by = None

    def record_login_success(self, ip: str | None = None) -> None:
        """Enregistre une connexion réussie."""
        self.last_login_at = datetime.now(timezone.utc)
        self.last_login_ip = ip
        self.login_count += 1
        self.failed_login_count = 0
        self.locked_until = None

    def record_login_failure(self, max_attempts: int = 5, lockout_minutes: int = 15) -> None:
        """Enregistre une tentative échouée et verrouille si nécessaire."""
        self.failed_login_count += 1
        if self.failed_login_count >= max_attempts:
            self.locked_until = datetime.now(timezone.utc) + timedelta(minutes=lockout_minutes)

    @property
    def full_name(self) -> str:
        """Retourne le nom complet de l'utilisateur."""
        return f"{self.first_name} {self.last_name}"

    def deactivate(self, reason: str | None = None) -> None:
        """Désactive le compte sans le supprimer (soft disable)."""
        self.is_active  = False
        self.updated_at = datetime.now(timezone.utc)

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"


# ════════════════════════════════════════════════════════════════════════════
# NOUVEAUX MODÈLES — Phase 2 (TÂCHE E du HANDOVER)
# user_identities, consent_logs, security_alerts
# Conformité : pharmafind_structure.md PARTIE 4 § 4.1
# ════════════════════════════════════════════════════════════════════════════

import enum as _enum


class IdentityType(str, _enum.Enum):
    CNI       = "cni"
    PASSEPORT = "passeport"
    SEJOUR    = "sejour"


class KycStatut(str, _enum.Enum):
    EN_ATTENTE = "en_attente"
    VALIDE     = "valide"
    REJETE     = "rejete"


class AlertStatut(str, _enum.Enum):
    NOUVELLE      = "nouvelle"
    EN_TRAITEMENT = "en_traitement"
    RESOLUE       = "resolue"
    FAUX_POSITIF  = "faux_positif"


class UserIdentity(Base):
    """
    Pièce d'identité vérifiée d'un patient (KYC).

    RÈGLES ABSOLUES (pharmafind_structure.md RÈGLE 8) :
    - Le document physique (fichier) est supprimé dans les 48h après validation KYC
    - Seul le hash du numéro de pièce est conservé pour garantir l'unicité
    - Le hash est SHA-256 + sel (IDENTITY_SALT) — non réversible
    - Cette table est séparée de users pour le cloisonnement des données
    """
    __tablename__ = "user_identities"

    id:             Mapped[int]           = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:        Mapped[int]           = mapped_column(
                        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
                    )
    type_piece:     Mapped[IdentityType]  = mapped_column(
                        Enum(IdentityType, values_callable=lambda e: [m.value for m in e]),
                        nullable=False
                    )
    # Hash SHA-256 du numéro de pièce + sel (IDENTITY_SALT) — JAMAIS le numéro en clair
    piece_hash:     Mapped[str]           = mapped_column(String(255), nullable=False, unique=True,
                                                           comment="SHA-256+sel non réversible")
    date_naissance: Mapped[datetime]      = mapped_column(DateTime, nullable=False)
    nom_piece:      Mapped[str]           = mapped_column(String(200), nullable=False)
    prenom_piece:   Mapped[str]           = mapped_column(String(200), nullable=False)

    kyc_statut:     Mapped[KycStatut]     = mapped_column(
                        Enum(KycStatut, values_callable=lambda e: [m.value for m in e]),
                        nullable=False, default=KycStatut.EN_ATTENTE
                    )
    kyc_valide_par: Mapped[int | None]    = mapped_column(
                        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
                    )
    kyc_valide_le:  Mapped[datetime|None] = mapped_column(DateTime, nullable=True)
    kyc_remarques:  Mapped[str | None]    = mapped_column(Text, nullable=True)
    created_at:     Mapped[datetime]      = mapped_column(
                        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
                    )

    # Relations
    user:           Mapped["User"]        = relationship("User", foreign_keys=[user_id])
    validateur:     Mapped["User | None"] = relationship("User", foreign_keys=[kyc_valide_par])

    @property
    def is_valide(self) -> bool:
        return self.kyc_statut == KycStatut.VALIDE

    def valider(self, par_admin_id: int) -> None:
        """Valide le KYC — déclencher la suppression du document physique dans le service."""
        self.kyc_statut     = KycStatut.VALIDE
        self.kyc_valide_par = par_admin_id
        self.kyc_valide_le  = datetime.now(timezone.utc)

    def rejeter(self, par_admin_id: int, remarques: str) -> None:
        """Rejette le KYC avec un motif obligatoire."""
        self.kyc_statut     = KycStatut.REJETE
        self.kyc_valide_par = par_admin_id
        self.kyc_valide_le  = datetime.now(timezone.utc)
        self.kyc_remarques  = remarques

    def __repr__(self) -> str:
        return f"<UserIdentity user_id={self.user_id} statut={self.kyc_statut}>"


class ConsentLog(Base):
    """
    Piste d'audit des consentements RGPD des utilisateurs.

    RÈGLE 9 (pharmafind_structure.md) :
    Chaque consentement est horodaté, versionné et conservé pour audit légal.
    Durée de conservation : durée de vie du compte + 5 ans.
    """
    __tablename__ = "consent_logs"

    id:                Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id:           Mapped[int]      = mapped_column(
                           Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
                       )
    # Type : 'cgu' | 'confidentialite' | 'autorites' | 'notifications'
    type_consentement: Mapped[str]      = mapped_column(String(100), nullable=False)
    # Version du document CGU/Confidentialité ex: '1.0', '1.1'
    version_document:  Mapped[str]      = mapped_column(String(20), nullable=False)
    accepte:           Mapped[bool]     = mapped_column(Boolean, nullable=False)
    ip_address:        Mapped[str|None] = mapped_column(String(45), nullable=True)
    user_agent:        Mapped[str|None] = mapped_column(Text, nullable=True)
    created_at:        Mapped[datetime] = mapped_column(
                           DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
                       )

    # Relation
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])

    def __repr__(self) -> str:
        return (f"<ConsentLog user_id={self.user_id} "
                f"type={self.type_consentement} v{self.version_document} "
                f"accepte={self.accepte}>")


class SecurityAlert(Base):
    """
    Alertes de sécurité — tentatives de fraude, anomalies, double inscription.

    Généré automatiquement par UniqueIdentityService et les middlewares de sécurité.
    Accessible uniquement par ADMIN et SUPER_ADMIN.
    """
    __tablename__ = "security_alerts"

    id:               Mapped[int]          = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Type d'alerte : 'double_inscription' | 'bruteforce' | 'anomalie_api' | 'autre'
    type_alerte:      Mapped[str]          = mapped_column(String(100), nullable=False)
    description:      Mapped[str]          = mapped_column(Text, nullable=False)
    ip_address:       Mapped[str|None]     = mapped_column(String(45), nullable=True)
    user_id:          Mapped[int|None]     = mapped_column(
                          Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
                      )
    donnees_contexte: Mapped[dict|None]    = mapped_column(JSON, nullable=True)
    statut:           Mapped[AlertStatut]  = mapped_column(
                          Enum(AlertStatut, values_callable=lambda e: [m.value for m in e]),
                          nullable=False, default=AlertStatut.NOUVELLE
                      )
    traite_par:       Mapped[int|None]     = mapped_column(
                          Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
                      )
    created_at:       Mapped[datetime]     = mapped_column(
                          DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
                      )

    # Relations
    user:          Mapped["User | None"] = relationship("User", foreign_keys=[user_id])
    administrateur:Mapped["User | None"] = relationship("User", foreign_keys=[traite_par])

    def marquer_resolue(self, par_admin_id: int) -> None:
        self.statut     = AlertStatut.RESOLUE
        self.traite_par = par_admin_id

    def marquer_faux_positif(self, par_admin_id: int) -> None:
        self.statut     = AlertStatut.FAUX_POSITIF
        self.traite_par = par_admin_id

    def __repr__(self) -> str:
        return f"<SecurityAlert type={self.type_alerte} statut={self.statut}>"
