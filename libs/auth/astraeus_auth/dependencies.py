"""FastAPI dependencies for authentication and authorization.

Drop-in replacements for the Phase 0 stub in apps/api/deps.py.
These validate JWT tokens from the Authorization header and enforce
role-based access control.
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Any

import structlog
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from astraeus_auth.config import AuthSettings
from astraeus_auth.models import Principal, Role
from astraeus_auth.tokens import TokenError, decode_token, token_to_principal

logger = structlog.get_logger()

# HTTP Bearer scheme — extracts token from Authorization: Bearer <token>
_bearer_scheme = HTTPBearer(auto_error=False)


def _get_auth_settings(request: Request) -> AuthSettings:
    """Get auth settings from app state, or create defaults."""
    settings = getattr(request.app.state, "auth_settings", None)
    if settings is None:
        settings = AuthSettings()
    return settings


def _is_public_path(path: str, public_paths: list[str]) -> bool:
    """Return True if ``path`` matches an entry in ``public_paths`` on a slash boundary."""
    for public_path in public_paths:
        if public_path == "/":
            if path == "/":
                return True
            continue
        normalized = public_path.rstrip("/")
        if not normalized:
            if path == "/":
                return True
            continue
        if path == normalized or path.startswith(f"{normalized}/"):
            return True
    return False


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> Principal:
    """Validate the JWT and return the authenticated Principal.

    This is the main auth dependency. Add it to any route that requires
    authentication:

        @router.get("/protected")
        async def protected(user: Annotated[Principal, Depends(get_current_user)]):
            ...

    Behavior:
    - If auth is disabled (dev mode): returns a dev principal
    - If the path is public (health, metrics): returns an anonymous viewer principal
    - If a Bearer token is provided: validates it and returns the Principal (401 if invalid)
    - If no token is provided and read_only_demo is enabled for GET/HEAD: returns demo viewer
    - If no token is provided: returns 401
    """
    auth_settings = _get_auth_settings(request)

    # Check if auth is disabled (local dev)
    if not auth_settings.enabled:
        return Principal.from_role(subject="dev", role=Role.OPERATOR)

    # Check if path is public (slash-boundary match)
    path = request.url.path
    if _is_public_path(path, auth_settings.public_paths):
        return Principal.from_role(subject="anonymous", role=Role.VIEWER)

    # Validate supplied token first (even in read-only demo mode)
    if credentials is None:
        if (
            not request.headers.get("authorization")
            and auth_settings.read_only_demo
            and request.method.upper() in {"GET", "HEAD"}
        ):
            return Principal.from_role(subject="demo", role=Role.VIEWER)
        logger.warning("auth.missing_token", path=path, method=request.method)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Validate token
    try:
        payload = decode_token(credentials.credentials, auth_settings)
        principal = token_to_principal(payload)
    except TokenError as e:
        logger.warning("auth.invalid_token", detail=e.detail, path=path)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid credentials: {e.detail}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e

    logger.debug(
        "auth.authenticated",
        subject=principal.subject,
        role=principal.role.value,
        path=path,
    )
    return principal


def require_role(
    *roles: Role,
) -> Callable[..., Coroutine[Any, Any, Principal]]:
    """Dependency factory: require the user to have one of the specified roles.

    Usage:
        @router.post("/strategies")
        async def create_strategy(
            user: Annotated[Principal, Depends(require_role(Role.OPERATOR, Role.SERVICE))],
        ):
            ...
    """

    async def _check_role(
        user: Principal = Depends(get_current_user),
    ) -> Principal:
        if user.role not in roles:
            logger.warning(
                "auth.insufficient_role",
                subject=user.subject,
                role=user.role.value,
                required=", ".join(r.value for r in roles),
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Insufficient permissions. Required role: {', '.join(r.value for r in roles)}"
                ),
            )
        return user

    return _check_role
