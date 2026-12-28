"""Request models for the FastAPI layer (Pydantic). Responses are the common envelope dicts built by the service."""
from __future__ import annotations

from typing import Dict, Optional

from pydantic import BaseModel, Field


class RunValidationRequest(BaseModel):
    as_of: Optional[str] = Field(None, description="ISO date used for the future-date check (default: today)")
    declared_currency: Optional[str] = Field(None, description="User-confirmed currency code, e.g. INR")
    declared_units: Dict[str, str] = Field(default_factory=dict)
