# ============================================================
# PharmaGeo CM — Schémas communs
# Fichier : backend/app/schemas/common.py
# Auteur  : Nathanael Ketsiam
# ============================================================
from __future__ import annotations
from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Format de réponse unifié pour tous les endpoints."""
    success: bool
    data:    T
    message: str = ""


class PaginatedResponse(BaseModel, Generic[T]):
    """Format paginé standard."""
    items:  list[T]
    total:  int
    page:   int
    pages:  int
    limit:  int
