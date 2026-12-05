"""Tests for the astraeus_auth library."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from astraeus_auth.config import AuthSettings
from astraeus_auth.dependencies import _is_public_path, get_current_user
from astraeus_auth.models import Principal, Role
from astraeus_auth.tokens import (
    TokenError,
    create_access_token,
    create_service_token,
    decode_token,
    token_to_principal,
)
from fastapi import HTTPException
from jose import jwt
from starlette.requests import Request


@pytest.fixture
def auth_settings() -> AuthSettings:
    return AuthSettings(jwt_secret="test-secret-key-for-testing")


class TestPrincipal:
    def test_operator_has_admin_permissions(self):
        p = Principal.from_role("user1", Role.OPERATOR)
        assert p.has_permission("write:strategies")
        assert p.has_permission("admin:all")

    def test_analyst_has_research_permissions(self):
        p = Principal.from_role("user2", Role.ANALYST)
        assert p.has_permission("write:agents")
        assert not p.has_permission("write:strategies")

    def test_viewer_has_minimal_permissions(self):
        p = Principal.from_role("user3", Role.VIEWER)
        assert not p.has_permission("write:agents")
        assert p.has_permission("read:market_data")

    def test_service_can_do_everything(self):
        p = Principal.from_role("workers", Role.SERVICE)
        assert p.has_permission("write:strategies")
        assert p.has_permission("admin:all")


class TestTokens:
    def test_create_and_decode_access_token(self, auth_settings: AuthSettings):
        token = create_access_token("operator", Role.OPERATOR, auth_settings)
        payload = decode_token(token, auth_settings)
        assert payload["sub"] == "operator"
        assert payload["role"] == "operator"
        assert payload["type"] == "access"

    def test_create_and_decode_service_token(self, auth_settings: AuthSettings):
        token = create_service_token("workers", auth_settings)
        payload = decode_token(token, auth_settings)
        assert payload["sub"] == "workers"
        assert payload["role"] == "service"
        assert payload["type"] == "service"
        assert payload["iss"] == auth_settings.jwt_issuer
        assert payload["aud"] == auth_settings.jwt_audience

    def test_expired_token_raises(self, auth_settings: AuthSettings):
        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": "user",
                "role": "operator",
                "iat": now - timedelta(hours=2),
                "exp": now - timedelta(hours=1),
                "iss": auth_settings.jwt_issuer,
                "aud": auth_settings.jwt_audience,
            },
            auth_settings.jwt_secret.get_secret_value(),
            algorithm=auth_settings.jwt_algorithm,
        )
        with pytest.raises(TokenError, match="Invalid token"):
            decode_token(token, auth_settings)

    def test_wrong_issuer_raises(self, auth_settings: AuthSettings):
        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": "user",
                "role": "operator",
                "iat": now,
                "exp": now + timedelta(minutes=5),
                "iss": "evil-issuer",
                "aud": auth_settings.jwt_audience,
            },
            auth_settings.jwt_secret.get_secret_value(),
            algorithm=auth_settings.jwt_algorithm,
        )
        with pytest.raises(TokenError, match="Invalid token"):
            decode_token(token, auth_settings)

    def test_wrong_audience_raises(self, auth_settings: AuthSettings):
        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": "user",
                "role": "operator",
                "iat": now,
                "exp": now + timedelta(minutes=5),
                "iss": auth_settings.jwt_issuer,
                "aud": "wrong-audience",
            },
            auth_settings.jwt_secret.get_secret_value(),
            algorithm=auth_settings.jwt_algorithm,
        )
        with pytest.raises(TokenError, match="Invalid token"):
            decode_token(token, auth_settings)

    def test_missing_iss_raises(self, auth_settings: AuthSettings):
        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": "user",
                "role": "operator",
                "iat": now,
                "exp": now + timedelta(minutes=5),
                "aud": auth_settings.jwt_audience,
            },
            auth_settings.jwt_secret.get_secret_value(),
            algorithm=auth_settings.jwt_algorithm,
        )
        with pytest.raises(TokenError, match="Invalid token"):
            decode_token(token, auth_settings)

    def test_missing_aud_raises(self, auth_settings: AuthSettings):
        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": "user",
                "role": "operator",
                "iat": now,
                "exp": now + timedelta(minutes=5),
                "iss": auth_settings.jwt_issuer,
            },
            auth_settings.jwt_secret.get_secret_value(),
            algorithm=auth_settings.jwt_algorithm,
        )
        with pytest.raises(TokenError, match="Invalid token"):
            decode_token(token, auth_settings)

    def test_missing_exp_raises(self, auth_settings: AuthSettings):
        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": "user",
                "role": "operator",
                "iat": now,
                "iss": auth_settings.jwt_issuer,
                "aud": auth_settings.jwt_audience,
            },
            auth_settings.jwt_secret.get_secret_value(),
            algorithm=auth_settings.jwt_algorithm,
        )
        with pytest.raises(TokenError, match="Invalid token"):
            decode_token(token, auth_settings)

    def test_invalid_token_raises(self, auth_settings: AuthSettings):
        with pytest.raises(TokenError, match="Invalid token"):
            decode_token("not-a-valid-jwt", auth_settings)

    def test_wrong_secret_raises(self, auth_settings: AuthSettings):
        token = create_access_token("user", Role.OPERATOR, auth_settings)
        wrong_settings = AuthSettings(jwt_secret="wrong-secret")
        with pytest.raises(TokenError, match="Invalid token"):
            decode_token(token, wrong_settings)

    def test_token_to_principal(self, auth_settings: AuthSettings):
        token = create_access_token("sahil", Role.OPERATOR, auth_settings)
        payload = decode_token(token, auth_settings)
        principal = token_to_principal(payload)
        assert principal.subject == "sahil"
        assert principal.role == Role.OPERATOR
        assert principal.has_permission("admin:all")

    def test_unknown_role_defaults_to_viewer(self):
        payload = {"sub": "unknown", "role": "superadmin"}
        principal = token_to_principal(payload)
        assert principal.role == Role.VIEWER
        assert not principal.has_permission("write:agents")


class TestAuthSettings:
    def test_defaults(self):
        settings = AuthSettings()
        assert settings.jwt_algorithm == "HS256"
        assert settings.enabled is True
        assert settings.read_only_demo is False
        assert "/health" in settings.public_paths
        assert "/version" in settings.public_paths
        assert "/metrics" in settings.public_paths


class TestAuthSettingsSecretValidation:
    @pytest.mark.unit
    def test_default_secret_allowed_in_local(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ASTRAEUS_ENV", "local")
        # Should not raise.
        AuthSettings()

    @pytest.mark.unit
    def test_default_secret_rejected_in_prod(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ASTRAEUS_ENV", "prod")
        monkeypatch.delenv("ASTRAEUS_AUTH_JWT_SECRET", raising=False)
        with pytest.raises(ValueError, match="default development"):
            AuthSettings()

    @pytest.mark.unit
    def test_strong_secret_passes_in_prod(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ASTRAEUS_ENV", "prod")
        s = AuthSettings(jwt_secret="a-real-strong-secret-from-vault")
        assert s.jwt_secret.get_secret_value() == "a-real-strong-secret-from-vault"

    @pytest.mark.unit
    def test_default_secret_rejected_in_staging(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ASTRAEUS_ENV", "staging")
        monkeypatch.delenv("ASTRAEUS_AUTH_JWT_SECRET", raising=False)
        with pytest.raises(ValueError, match="default development"):
            AuthSettings()

    @pytest.mark.unit
    @pytest.mark.parametrize("env_name", ["ci", "staging", "prod"])
    def test_disabled_auth_rejected_outside_local(
        self, monkeypatch: pytest.MonkeyPatch, env_name: str
    ) -> None:
        monkeypatch.setenv("ASTRAEUS_ENV", env_name)
        with pytest.raises(ValueError, match="auth disabled"):
            AuthSettings(enabled=False, jwt_secret="a-real-strong-secret-from-vault")

    @pytest.mark.unit
    def test_disabled_auth_allowed_in_local(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ASTRAEUS_ENV", "local")
        s = AuthSettings(enabled=False)
        assert s.enabled is False


class TestPublicPathMatchingAndDemoMode:
    @pytest.mark.unit
    def test_slash_boundary_public_paths(self) -> None:
        public = ["/docs", "/health", "/"]
        assert _is_public_path("/docs", public) is True
        assert _is_public_path("/docs/", public) is True
        assert _is_public_path("/docs/oauth2-redirect", public) is True
        assert _is_public_path("/docs_evil", public) is False
        assert _is_public_path("/health_bypass", public) is False
        assert _is_public_path("/", ["/"]) is True
        assert _is_public_path("/md/bars", ["/"]) is False

    @pytest.mark.unit
    async def test_demo_mode_get_resolves_viewer_and_bad_token_fails(self) -> None:
        class _State:
            auth_settings = AuthSettings(
                jwt_secret="test-secret-key-for-testing",
                read_only_demo=True,
            )

        class _App:
            state = _State()

        def _make_request(
            method: str, path: str, headers: list[tuple[bytes, bytes]] | None = None
        ) -> Request:
            scope = {
                "type": "http",
                "method": method,
                "path": path,
                "headers": headers or [],
                "app": _App(),
            }
            return Request(scope)

        viewer = await get_current_user(_make_request("GET", "/md/bars"), credentials=None)
        assert viewer.role == Role.VIEWER
        assert viewer.subject == "demo"

        head_viewer = await get_current_user(_make_request("HEAD", "/md/bars"), credentials=None)
        assert head_viewer.role == Role.VIEWER

        with pytest.raises(HTTPException) as exc_post:
            await get_current_user(_make_request("POST", "/md/backfill"), credentials=None)
        assert exc_post.value.status_code == 401

        from fastapi.security import HTTPAuthorizationCredentials

        with pytest.raises(HTTPException) as exc_bad_token:
            await get_current_user(
                _make_request("GET", "/md/bars", headers=[(b"authorization", b"Bearer bad")]),
                credentials=HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad"),
            )
        assert exc_bad_token.value.status_code == 401
