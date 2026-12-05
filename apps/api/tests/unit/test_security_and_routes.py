"""Security, auth, demo guard, middleware order, and OpenAPI/INV-1 tests (E01-S1)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

import pytest
from astraeus_api import create_app
from astraeus_api.deps import Principal, Role, get_current_user, get_db_session
from astraeus_auth.tokens import create_access_token, create_service_token
from astraeus_config import (
    AppSettings,
    DatabaseSettings,
    Environment,
    MinIOSettings,
    ObservabilitySettings,
    RedisSettings,
    Settings,
)
from fastapi import Depends
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient
from jose import jwt
from pydantic import SecretStr

_STRONG_JWT_SECRET = "super-strong-prod-jwt-secret-for-testing-only"
_PUBLIC_APP_PATHS = frozenset(
    {
        "/healthz",
        "/readyz",
        "/version",
        "/metrics",
        "/openapi.json",
        "/docs",
        "/docs/oauth2-redirect",
        "/redoc",
    }
)


def _prod_settings(*, read_only_demo: bool = False) -> Settings:
    return Settings(
        env=Environment.PROD,
        read_only_demo=read_only_demo,
        app=AppSettings(name="api", version="0.1.0-test"),
        db=DatabaseSettings(
            host="localhost",
            port=5432,
            user="test",
            password=SecretStr("strong-prod-db-password"),
            name="astraeus_test",
        ),
        minio=MinIOSettings(secret_key=SecretStr("strong-prod-minio-secret")),
        redis=RedisSettings(),
        observability=ObservabilitySettings(log_format="console", log_level="WARNING"),
    )


def _has_auth_dependency(dependant: Dependant) -> bool:
    for dep in dependant.dependencies:
        if dep.call is get_current_user or _has_auth_dependency(dep):
            return True
    return False


class _FakeResult:
    def scalars(self) -> _FakeResult:
        return self

    def all(self) -> list[Any]:
        return []

    def fetchall(self) -> list[Any]:
        return []

    def one_or_none(self) -> None:
        return None


class _FakeAsyncSession:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _FakeResult:
        return _FakeResult()


@pytest.mark.unit
def test_openapi_has_zero_unguarded_non_health_routes_and_zero_broker_routes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """INV-1 + E01-REQ-01 + E01-REQ-06: all business routes guarded, no SQL/broker routes."""
    monkeypatch.setenv("ASTRAEUS_ENV", "prod")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)
    app = create_app(_prod_settings())

    schema = app.openapi()
    paths = schema["paths"]

    # E01-REQ-06 / INV-4: Dynamic SQL DDL/DML routes must be absent
    assert "/features/register" not in paths
    assert "/features/{name}/backfill" not in paths

    # INV-1: Zero order/broker/OMS/trade-routing routes
    forbidden_fragments = ("order", "broker", "oms", "trade", "execute")
    for path in paths:
        lower = path.lower()
        assert not any(frag in lower for frag in forbidden_fragments), (
            f"Forbidden analysis-only violation route found: {path}"
        )

    # E01-REQ-01: Every non-health APIRoute must resolve get_current_user and declare HTTPBearer
    unguarded_routes: list[str] = []
    for route in app.routes:
        if not isinstance(route, APIRoute) or route.path in _PUBLIC_APP_PATHS:
            continue
        if not _has_auth_dependency(route.dependant):
            unguarded_routes.append(f"{sorted(route.methods)} {route.path}")
        path_item = paths.get(route.path, {})
        for method in route.methods:
            op = path_item.get(method.lower(), {})
            if not op.get("security"):
                unguarded_routes.append(f"OpenAPI missing security: {method} {route.path}")

    assert unguarded_routes == []


@pytest.mark.unit
async def test_unauthenticated_prod_routes_return_401(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """E01-REQ-01 / INV-3: every non-health route rejects anonymous callers with 401 in prod."""
    monkeypatch.setenv("ASTRAEUS_ENV", "prod")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)
    app = create_app(_prod_settings(read_only_demo=False))

    sample_targets = [
        ("GET", "/features"),
        ("GET", "/features/momentum"),
        ("GET", "/features/momentum/runs"),
        ("GET", "/md/runs"),
        ("GET", "/md/runs/run-1"),
        ("GET", "/md/lineage"),
        ("GET", "/md/gaps"),
        ("GET", "/md/bars?symbol=AAPL"),
        ("GET", "/md/dlq"),
        ("POST", "/md/backfill"),
        ("POST", "/md/replay"),
        ("GET", "/altdata/documents"),
        ("GET", "/altdata/sentiment?ticker=AAPL"),
        ("POST", "/altdata/ingest/manual"),
        ("GET", "/altdata/topics"),
        ("POST", "/rag/retrieve"),
        ("GET", "/rag/chunks/00000000-0000-0000-0000-000000000000"),
        ("POST", "/agents/runs"),
        ("GET", "/agents/runs/00000000-0000-0000-0000-000000000000"),
        ("GET", "/agents/runs/00000000-0000-0000-0000-000000000000/trace"),
        ("GET", "/reco/runs?date=2026-12-05"),
        ("GET", "/reco/run/00000000-0000-0000-0000-000000000000"),
        ("GET", "/reco/recommendations?run_id=00000000-0000-0000-0000-000000000000"),
        ("POST", "/reco/recommendations/00000000-0000-0000-0000-000000000000/decide"),
        ("GET", "/reco/regime?date=2026-12-05"),
        ("POST", "/reco/replay"),
        ("GET", "/hitl/items"),
        ("POST", "/hitl/items/00000000-0000-0000-0000-000000000000/claim"),
        ("POST", "/hitl/items/00000000-0000-0000-0000-000000000000/approve"),
        ("POST", "/hitl/items/00000000-0000-0000-0000-000000000000/reject"),
        ("POST", "/hitl/items/00000000-0000-0000-0000-000000000000/edit"),
    ]

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for method, path in sample_targets:
            resp = await client.request(method, path)
            assert resp.status_code == 401, f"{method} {path} returned {resp.status_code}"

        # Health endpoints remain accessible without auth
        assert (await client.get("/healthz")).status_code == 200
        assert (await client.get("/version")).status_code == 200
        assert (await client.get("/metrics")).status_code == 200


@pytest.mark.unit
async def test_deleted_feature_sql_routes_return_404_or_405(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """E01-REQ-06 / INV-4: deleted feature register & backfill routes return 404/405."""
    monkeypatch.setenv("ASTRAEUS_ENV", "prod")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)
    app = create_app(_prod_settings())
    token = create_access_token("op", Role.OPERATOR, app.state.auth_settings)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r_reg = await client.post("/features/register", json={}, headers=headers)
        r_bf = await client.post("/features/x/backfill", json={}, headers=headers)

    assert r_reg.status_code in {404, 405}
    assert r_bf.status_code in {404, 405}


@pytest.mark.unit
async def test_invalid_jwt_claims_return_401(monkeypatch: pytest.MonkeyPatch) -> None:
    """E01-REQ-02: expired, forged, wrong iss, or wrong aud tokens fail with 401."""
    monkeypatch.setenv("ASTRAEUS_ENV", "prod")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)
    app = create_app(_prod_settings())
    auth_cfg = app.state.auth_settings
    now = datetime.now(UTC)

    bad_tokens = [
        "not-a-jwt",
        jwt.encode(
            {
                "sub": "u",
                "role": "operator",
                "iat": now - timedelta(hours=2),
                "exp": now - timedelta(minutes=1),
                "iss": auth_cfg.jwt_issuer,
                "aud": auth_cfg.jwt_audience,
            },
            _STRONG_JWT_SECRET,
            algorithm="HS256",
        ),
        jwt.encode(
            {
                "sub": "u",
                "role": "operator",
                "iat": now,
                "exp": now + timedelta(minutes=10),
                "iss": "wrong-issuer",
                "aud": auth_cfg.jwt_audience,
            },
            _STRONG_JWT_SECRET,
            algorithm="HS256",
        ),
        jwt.encode(
            {
                "sub": "u",
                "role": "operator",
                "iat": now,
                "exp": now + timedelta(minutes=10),
                "iss": auth_cfg.jwt_issuer,
                "aud": "wrong-audience",
            },
            _STRONG_JWT_SECRET,
            algorithm="HS256",
        ),
        jwt.encode(
            {
                "sub": "u",
                "role": "operator",
                "iat": now,
                "exp": now + timedelta(minutes=10),
                "iss": auth_cfg.jwt_issuer,
                "aud": auth_cfg.jwt_audience,
            },
            "wrong-secret",
            algorithm="HS256",
        ),
    ]

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for tok in bad_tokens:
            resp = await client.get("/features", headers={"Authorization": f"Bearer {tok}"})
            assert resp.status_code == 401


@pytest.mark.unit
async def test_prefix_collision_paths_are_not_treated_as_public(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """E01-REQ-04: /docs_evil and /health_bypass require auth and return 401."""
    monkeypatch.setenv("ASTRAEUS_ENV", "prod")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)
    app = create_app(_prod_settings())

    @app.get("/docs_evil")
    async def _docs_evil(_user: Annotated[Principal, Depends(get_current_user)]) -> dict[str, str]:
        return {"ok": "no"}

    @app.get("/health_bypass")
    async def _health_bypass(
        _user: Annotated[Principal, Depends(get_current_user)],
    ) -> dict[str, str]:
        return {"ok": "no"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/docs_evil")).status_code == 401
        assert (await client.get("/health_bypass")).status_code == 401


@pytest.mark.unit
def test_create_app_rejects_disabled_auth_outside_local(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """E01-REQ-05: create_app refuses to start outside local when auth is disabled."""
    monkeypatch.setenv("ASTRAEUS_AUTH_ENABLED", "false")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)

    for env_val in ("ci", "staging", "prod"):
        monkeypatch.setenv("ASTRAEUS_ENV", env_val)
        with pytest.raises(ValueError, match="auth disabled"):
            AuthSettings_check = create_app(
                Settings(
                    env=Environment(env_val),
                    db=DatabaseSettings(password=SecretStr("strong-db")),
                    minio=MinIOSettings(secret_key=SecretStr("strong-minio")),
                )
            )
            assert AuthSettings_check is None


@pytest.mark.unit
async def test_proxy_headers_runs_before_rate_limit_and_keys_by_forwarded_ip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """E01-REQ-03: ProxyHeadersMiddleware resolves client IP before RateLimitMiddleware."""
    monkeypatch.setenv("ASTRAEUS_ENV", "prod")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)
    monkeypatch.setenv("ASTRAEUS_API_FORWARDED_ALLOW_IPS", "127.0.0.1")
    monkeypatch.setenv("ASTRAEUS_RATE_LIMIT_RECO_REPLAY", "2")
    monkeypatch.delenv("ASTRAEUS_RATE_LIMIT_REDIS_URL", raising=False)

    app = create_app(_prod_settings())
    service_token = create_service_token("workers", app.state.auth_settings)
    headers_base = {"Authorization": f"Bearer {service_token}"}

    transport = ASGITransport(app=app, client=("127.0.0.1", 50000))
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Client IP 198.51.100.10 exhausts limit=2
        for _ in range(2):
            r = await client.post(
                "/reco/replay",
                json={"date": "2026-12-05"},
                headers={**headers_base, "X-Forwarded-For": "198.51.100.10"},
            )
            assert r.status_code == 202

        r_limited = await client.post(
            "/reco/replay",
            json={"date": "2026-12-05"},
            headers={**headers_base, "X-Forwarded-For": "198.51.100.10"},
        )
        assert r_limited.status_code == 429

        # Different forwarded client IP 198.51.100.20 has an independent bucket
        r_other = await client.post(
            "/reco/replay",
            json={"date": "2026-12-05"},
            headers={**headers_base, "X-Forwarded-For": "198.51.100.20"},
        )
        assert r_other.status_code == 202


@pytest.mark.unit
async def test_read_only_demo_allows_anon_gets_as_viewer_and_blocks_mutations_with_403(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """E01-REQ-07 / INV-7: READ_ONLY_DEMO blocks mutations with 403 problem+json and allows anon GETs."""
    monkeypatch.setenv("ASTRAEUS_ENV", "prod")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)
    app = create_app(_prod_settings(read_only_demo=True))

    async def _fake_db() -> Any:
        yield _FakeAsyncSession()

    app.dependency_overrides[get_db_session] = _fake_db

    @app.api_route("/_test/demo-probe", methods=["GET", "HEAD"])
    async def _demo_probe(
        user: Annotated[Principal, Depends(get_current_user)],
    ) -> dict[str, str]:
        return {"subject": user.subject, "role": user.role.value}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Anonymous GET resolves Role.VIEWER and reaches handler
        r_get = await client.get("/features")
        assert r_get.status_code == 200
        assert r_get.json() == []

        r_probe_get = await client.get("/_test/demo-probe")
        assert r_probe_get.status_code == 200
        assert r_probe_get.json() == {"subject": "demo", "role": "viewer"}

        r_head = await client.head("/_test/demo-probe")
        assert r_head.status_code == 200

        # Invalid bearer token on GET still fails with 401
        r_bad = await client.get("/features", headers={"Authorization": "Bearer invalid-token"})
        assert r_bad.status_code == 401

        # Non-health mutations return 403 application/problem+json
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            r_mut = await client.request(method, "/md/backfill", json={})
            assert r_mut.status_code == 403
            assert r_mut.headers["content-type"].startswith("application/problem+json")
            body = r_mut.json()
            assert body["status"] == 403
            assert body["code"] == "astraeus.api.read_only_demo"

        # Health endpoints remain unaffected
        assert (await client.get("/healthz")).status_code == 200
        assert (await client.get("/version")).status_code == 200


@pytest.mark.unit
async def test_viewer_role_blocked_on_post_routes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Viewer bearer token cannot invoke operator/service POST routes (403)."""
    monkeypatch.setenv("ASTRAEUS_ENV", "prod")
    monkeypatch.setenv("ASTRAEUS_AUTH_JWT_SECRET", _STRONG_JWT_SECRET)
    app = create_app(_prod_settings(read_only_demo=False))
    viewer_token = create_access_token("viewer-user", Role.VIEWER, app.state.auth_settings)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/md/backfill",
            json={"symbols": ["AAPL"], "start": "2026-01-01", "end": "2026-01-02"},
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert resp.status_code == 403
