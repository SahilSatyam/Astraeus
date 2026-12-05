"""Feature store API routes.

Endpoints:
- GET  /features             — list registered features (filterable by group, owner)
- GET  /features/{name}      — get feature definition details
- GET  /features/{name}/runs — list materialization runs for a feature
"""

from __future__ import annotations

from typing import Annotated

from astraeus_domain.exceptions import NotFoundError
from astraeus_features.models import MaterializationRun
from astraeus_features.registry import get_definition, list_features
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select

from astraeus_api.deps import DbSession, Principal, get_current_user

router = APIRouter(prefix="/features", tags=["features"])


# --- Request/Response schemas ---


class FeatureListItem(BaseModel):
    name: str
    group: str
    entity: str
    dtype: str
    description: str | None = None
    owner: str | None = None
    materialization: str
    definition_hash: str
    table_name: str
    registered_at: str
    updated_at: str


class FeatureDetail(BaseModel):
    name: str
    group: str
    entity: str
    dtype: str
    description: str | None = None
    dependencies: dict[str, object] | None = None
    transform_sql: str | None = None
    definition_hash: str
    materialization: str
    freshness_sla_seconds: int | None = None
    knowledge_lag_seconds: int
    owner: str | None = None
    tags: dict[str, object] | None = None
    table_name: str
    code_commit: str | None = None
    registered_at: str
    updated_at: str


class MaterializationRunResponse(BaseModel):
    id: str
    feature_name: str
    definition_hash: str
    start_date: str
    end_date: str
    status: str
    rows_written: int
    run_hash: str | None = None
    started_at: str
    completed_at: str | None = None
    error: str | None = None


# --- Endpoints ---


@router.get("", response_model=list[FeatureListItem], summary="List registered features")
async def list_features_route(
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
    group: str | None = Query(default=None, description="Filter by feature group"),
    owner: str | None = Query(default=None, description="Filter by owner"),
) -> list[FeatureListItem]:
    """List all registered features, optionally filtered by group or owner."""
    features = await list_features(session, group=group, owner=owner)

    return [
        FeatureListItem(
            name=f.name,
            group=f.group,
            entity=f.entity,
            dtype=f.dtype,
            description=f.description,
            owner=f.owner,
            materialization=f.materialization,
            definition_hash=f.definition_hash,
            table_name=f.table_name,
            registered_at=f.registered_at.isoformat(),
            updated_at=f.updated_at.isoformat(),
        )
        for f in features
    ]


@router.get("/{name}", response_model=FeatureDetail, summary="Get feature details")
async def get_feature_route(
    name: str,
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
) -> FeatureDetail:
    """Get full details of a registered feature definition."""
    feature = await get_definition(session, name)
    if feature is None:
        raise NotFoundError(
            f"Feature {name!r} not found",
            code="astraeus.features.not_found",
        )

    return FeatureDetail(
        name=feature.name,
        group=feature.group,
        entity=feature.entity,
        dtype=feature.dtype,
        description=feature.description,
        dependencies=feature.dependencies,
        transform_sql=feature.transform_sql,
        definition_hash=feature.definition_hash,
        materialization=feature.materialization,
        freshness_sla_seconds=feature.freshness_sla_seconds,
        knowledge_lag_seconds=feature.knowledge_lag_seconds,
        owner=feature.owner,
        tags=feature.tags,
        table_name=feature.table_name,
        code_commit=feature.code_commit,
        registered_at=feature.registered_at.isoformat(),
        updated_at=feature.updated_at.isoformat(),
    )


@router.get(
    "/{name}/runs",
    response_model=list[MaterializationRunResponse],
    summary="List materialization runs",
)
async def list_runs_route(
    name: str,
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
    status: str | None = Query(default=None, description="Filter by status"),
    limit: int = Query(default=20, le=100),
) -> list[MaterializationRunResponse]:
    """List materialization runs for a feature, newest first."""
    query = select(MaterializationRun).where(MaterializationRun.feature_name == name)

    if status:
        query = query.where(MaterializationRun.status == status)

    query = query.order_by(MaterializationRun.started_at.desc()).limit(limit)
    result = await session.execute(query)
    runs = result.scalars().all()

    return [
        MaterializationRunResponse(
            id=str(run.id),
            feature_name=run.feature_name,
            definition_hash=run.definition_hash,
            start_date=run.start_date.isoformat(),
            end_date=run.end_date.isoformat(),
            status=run.status,
            rows_written=run.rows_written,
            run_hash=run.run_hash,
            started_at=run.started_at.isoformat(),
            completed_at=run.completed_at.isoformat() if run.completed_at else None,
            error=run.error,
        )
        for run in runs
    ]
