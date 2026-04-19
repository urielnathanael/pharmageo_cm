# PharmaGeo CM - Models initialization
# IMPORTANT: TOUS les modèles sont maintenant dans models.py
# Plus de dépendances circulaires!

# Importer TOUS les modèles depuis models.py
from app.models.models import (
    User,
    UserRole,
    Pharmacy,
    PharmacyStock,
    Medication,
    AuditLog,
    ConnectionLog,
    RefreshToken,
    PasswordResetToken,
    StockAlert,
    SearchLog,
    DataErrorReport,
    Prescription,
    PharmacyAPIKey,
    TrafficLog,
    VerificationStatus,
    ConnectionEventType,
    AlertType,
    ReportStatus,
    PrescriptionStatus,
    ErrorType,
    TrafficLevel,
    TravelMode,
)

# Exporter tout
__all__ = [
    "User", "UserRole",
    "Pharmacy", "PharmacyStock", "Medication",
    "AuditLog", "ConnectionLog", "RefreshToken",
    "PasswordResetToken", "StockAlert", "SearchLog",
    "DataErrorReport", "Prescription", "PharmacyAPIKey",
    "TrafficLog",
    "VerificationStatus", "ConnectionEventType",
    "AlertType", "ReportStatus", "PrescriptionStatus",
    "ErrorType", "TrafficLevel", "TravelMode",
    "UserIdentity", "ConsentLog", "SecurityAlert",
    "IdentityType", "KycStatut", "AlertStatut",
]

# Nouveaux modèles Phase 2 (TÂCHE E)
from app.models.models import (
    UserIdentity, ConsentLog, SecurityAlert,
    IdentityType, KycStatut, AlertStatut,
)
