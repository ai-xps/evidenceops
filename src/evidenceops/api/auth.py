"""Local development authentication. This is not production identity."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Header, HTTPException, status

from evidenceops.config import get_settings


@dataclass(frozen=True)
class Principal:
    sub: str
    tenant_id: str
    roles: tuple[str, ...]

    @property
    def is_reviewer(self) -> bool:
        return "reviewer" in self.roles


def _directory() -> dict[str, Principal]:
    settings = get_settings()
    return {
        settings.evidenceops_local_analyst_token: Principal(
            "user-analyst", "tenant-demo", ("analyst",)
        ),
        settings.evidenceops_local_reviewer_token: Principal(
            "user-reviewer", "tenant-demo", ("reviewer",)
        ),
        settings.evidenceops_local_other_token: Principal(
            "user-other", "tenant-other", ("analyst",)
        ),
    }


def require_principal(authorization: str | None = Header(default=None)) -> Principal:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthenticated")
    token = authorization.removeprefix("Bearer ").strip()
    principal = _directory().get(token)
    if principal is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthenticated")
    return principal
