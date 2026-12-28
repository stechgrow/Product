"""Authorization interface. The real tenant/role check is the auth owner's shared dependency.

ASSUMPTION [CLARIFY]: role names. Release 1 assumes admin, analyst, viewer. Viewers can read; only admin and
analyst can start validation. Replace `Authorizer` with the shared dependency when it exists.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Set


class Forbidden(Exception):
    pass


@dataclass(frozen=True)
class AuthContext:
    tenant_id: str
    user_id: str
    role: str


DEFAULT_PERMISSIONS: Dict[str, Set[str]] = {
    "validation:run": {"admin", "analyst"},
    "validation:read": {"admin", "analyst", "viewer"},
    "eda:read": {"admin", "analyst", "viewer"},
    "analysis:read": {"admin", "analyst", "viewer"},
}


class Authorizer:
    def __init__(self, permissions: Dict[str, Set[str]] = None):
        self.permissions = permissions or DEFAULT_PERMISSIONS

    def check(self, auth: AuthContext, action: str) -> None:
        if not auth or not auth.tenant_id:
            raise Forbidden("no tenant")
        if auth.role not in self.permissions.get(action, set()):
            raise Forbidden(f"role '{auth.role}' may not {action}")
