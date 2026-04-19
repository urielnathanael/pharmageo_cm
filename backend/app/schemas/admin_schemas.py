# ============================================================================
# PharmaGeo CM — schemas.py
# Nathanael Ketsiam — Schémas Pydantic
# ============================================================================

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, TypeVar, Generic, List, Any
from enum import Enum
from datetime import datetime

# ============================================================================
# GENERIC RESPONSE WRAPPER
# ============================================================================

T = TypeVar('T')

class StandardResponse(BaseModel, Generic[T]):
    """
    Wrapper standardisé pour toutes les réponses API
    Format : { success, data, message }
    """
    success: bool
    data: Optional[T] = None
    message: str = ""

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "data": {...},
                "message": "Succès"
            }
        }


# ============================================================================
# ADMIN DASHBOARD SCHEMAS
# ============================================================================

class AdminStatsSchema(BaseModel):
    """Réponse GET /api/v1/admin/stats"""
    total_pharmacies: int
    total_medicines: int
    total_users: int
    uptime_percentage: float = Field(ge=0, le=100)

    class Config:
        json_schema_extra = {
            "example": {
                "total_pharmacies": 143,
                "total_medicines": 2847,
                "total_users": 1204,
                "uptime_percentage": 99.9
            }
        }


class ReservationsTrendSchema(BaseModel):
    """Réponse GET /api/v1/admin/stats/reservations-trend"""
    labels: List[str] = Field(default=['LUN', 'MAR', 'MER', 'JEU', 'VEN', 'SAM', 'DIM'])
    values: List[int]

    class Config:
        json_schema_extra = {
            "example": {
                "labels": ["LUN", "MAR", "MER", "JEU", "VEN", "SAM", "DIM"],
                "values": [120, 150, 100, 200, 180, 220, 280]
            }
        }


class NetworkDistributionItemSchema(BaseModel):
    """Item de répartition réseau"""
    label: str
    value: int
    percentage: int = Field(ge=0, le=100)

    class Config:
        json_schema_extra = {
            "example": {
                "label": "Standard Cloud",
                "value": 100,
                "percentage": 70
            }
        }


class NetworkDistributionSchema(BaseModel):
    """Réponse GET /api/v1/admin/stats/network-distribution"""
    items: List[NetworkDistributionItemSchema]

    class Config:
        json_schema_extra = {
            "example": {
                "items": [
                    {"label": "Standard Cloud", "value": 100, "percentage": 70},
                    {"label": "Direct Vault API", "value": 28, "percentage": 20},
                    {"label": "On-Premise Hub", "value": 15, "percentage": 10}
                ]
            }
        }


class CriticalAlertSchema(BaseModel):
    """Item d'alerte critique"""
    id: str
    type: str  # "sync", "security", "database"
    title: str
    description: str
    timestamp: datetime
    severity: str = "critical"

    class Config:
        json_schema_extra = {
            "example": {
                "id": "1",
                "type": "sync",
                "title": "Échec de synchronisation - Hub #082",
                "description": "Latence réseau supérieure à 500ms détectée à Lyon Sud.",
                "timestamp": "2024-05-24T22:01:00.000Z",
                "severity": "critical"
            }
        }


class CriticalAlertsSchema(BaseModel):
    """Réponse GET /api/v1/admin/alerts/critical"""
    alerts: List[CriticalAlertSchema]

    class Config:
        json_schema_extra = {
            "example": {
                "alerts": [
                    {
                        "id": "1",
                        "type": "sync",
                        "title": "Échec de synchronisation - Hub #082",
                        "description": "Latence réseau supérieure à 500ms.",
                        "timestamp": "2024-05-24T22:01:00.000Z",
                        "severity": "critical"
                    }
                ]
            }
        }


class ServerHealthSchema(BaseModel):
    """Réponse GET /api/v1/admin/server-health"""
    cpu_usage: float = Field(ge=0, le=100)
    ram_usage: float = Field(ge=0, le=100)
    disk_usage: float = Field(ge=0, le=100)
    uptime_percentage: float = Field(ge=0, le=100)

    class Config:
        json_schema_extra = {
            "example": {
                "cpu_usage": 60.5,
                "ram_usage": 80.2,
                "disk_usage": 45.0,
                "uptime_percentage": 99.9
            }
        }


# ============================================================================
# USER SCHEMAS (pour contexte)
# ============================================================================

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    phone: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: int
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# PHARMACY SCHEMAS (pour contexte)
# ============================================================================

class PharmacyBase(BaseModel):
    name: str
    address: str
    latitude: float
    longitude: float
    phone: str


class PharmacyCreate(PharmacyBase):
    owner_id: int


class PharmacyResponse(PharmacyBase):
    id: int
    is_verified: bool
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================================
# ERROR RESPONSE
# ============================================================================

class ErrorResponse(BaseModel):
    """Format d'erreur standardisé"""
    success: bool = False
    data: None = None
    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "success": False,
                "data": None,
                "message": "Erreur lors de la récupération des données"
            }
        }
