# PharmaGeo CM — Schémas Pydantic centralisés
# Séparés des routers conformément à pharmafind_python_angular.md
from app.schemas.auth import (
    LoginRequest, LoginSuccessData, LogoutRequest, 
    RegisterPatientRequest, RegisterPharmacienRequest,
    RefreshTokenRequest, RefreshTokenData, ApiResponse
)
from app.schemas.user import UserResponse, UserCreateRequest, UserUpdateRequest
from app.schemas.pharmacie import PharmacieResponse, PharmacieRegisterRequest
from app.schemas.search import SearchResponse, SearchResult
from app.schemas.common import ApiResponse, PaginatedResponse
