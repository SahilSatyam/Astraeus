"""Market data API routes.

Endpoints:
- POST /md/backfill — trigger a backfill ingestion run
- GET  /md/runs/{run_id} — get ingestion run status
- GET  /md/lineage — query data lineage for a specific row
- GET  /md/gaps — list detected data gaps
- GET  /md/bars — query stored bars
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Annotated

from astraeus_domain import AstraeusError
from astraeus_domain.exceptions import NotFoundError
from astraeus_marketdata.adapters.alpaca import AlpacaAdapter
from astraeus_marketdata.adapters.alphavantage import AlphaVantageAdapter
from astraeus_marketdata.adapters.fred import FredAdapter
from astraeus_marketdata.adapters.polygon import PolygonAdapter
from astraeus_marketdata.adapters.yahoo import YahooAdapter
from astraeus_marketdata.dlq import get_dlq_entries
from astraeus_marketdata.ingestion import IngestionRun, run_ingestion
from astraeus_marketdata.models import DataGap, DataLineage, IngestionRunRecord, MarketBarRaw
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from astraeus_api.deps import (
    DbSession,
    Principal,
    Role,
    SettingsDep,
    get_current_user,
    require_role,
)

if TYPE_CHECKING:
    from astraeus_marketdata.adapters.base import BaseAdapter

router = APIRouter(prefix="/md", tags=["market-data"])

# --- Request/Response schemas ---


class BackfillRequest(BaseModel):
    source: str = Field(default="yahoo", description="Data source adapter to use")
    symbols: list[str] = Field(..., description="List of ticker symbols", min_length=1)
    start: date = Field(..., description="Start date (inclusive)")
    end: date = Field(..., description="End date (inclusive)")
    resolution: str = Field(default="1d", description="Bar resolution (1d, 1h, 1m)")
    dry_run: bool = Field(default=False, description="If true, fetch but don't persist")


class BackfillResponse(BaseModel):
    run_id: str
    source: str
    status: str
    symbols_count: int
    rows_fetched: int
    rows_written: int
    rows_skipped: int
    started_at: str
    completed_at: str | None


class LineageEntry(BaseModel):
    target_table: str
    target_pk: dict[str, str]
    source: str
    source_endpoint: str | None
    source_response_hash: str
    source_response_uri: str | None
    schema_version: int
    ingest_run_id: str
    written_at: str


class GapEntry(BaseModel):
    symbol: str
    resolution: str
    expected_ts: str
    detected_at: str
    resolved_at: str | None


class BarEntry(BaseModel):
    symbol: str
    ts: str
    resolution: str
    open: str
    high: str
    low: str
    close: str
    volume: int | None
    vwap: str | None
    source: str


# --- In-memory run cache (hot path; DB is source of truth) ---
_runs: dict[str, IngestionRun] = {}


# --- Endpoints ---


@router.post("/backfill", response_model=BackfillResponse, summary="Trigger a backfill run")
async def backfill(
    request: BackfillRequest,
    session: DbSession,
    settings: SettingsDep,
    user: Annotated[Principal, Depends(require_role(Role.OPERATOR, Role.SERVICE))],
) -> BackfillResponse:
    """Start a market data backfill for the given symbols and date range."""
    # Select adapter based on source
    adapter: BaseAdapter
    if request.source == "yahoo":
        adapter = YahooAdapter()
    elif request.source == "alpaca":
        adapter = AlpacaAdapter(
            api_key=settings.alpaca_api_key,
            api_secret=settings.alpaca_api_secret,
        )
    elif request.source == "polygon":
        adapter = PolygonAdapter(api_key=settings.polygon_api_key)
    elif request.source == "alphavantage":
        adapter = AlphaVantageAdapter(api_key=settings.alphavantage_api_key)
    elif request.source == "fred":
        adapter = FredAdapter(api_key=settings.fred_api_key)
    else:
        raise AstraeusError(
            f"Unsupported source: {request.source}",
            code="astraeus.md.unsupported_source",
            status=400,
        )

    try:
        run = await run_ingestion(
            adapter=adapter,
            session=session,
            symbols=request.symbols,
            start=request.start,
            end=request.end,
            resolution=request.resolution,
        )
        _runs[str(run.run_id)] = run

        # Persist run record to DB
        run_record = IngestionRunRecord(
            run_id=run.run_id,
            source=run.source,
            symbols={"symbols": run.symbols},
            start_date=run.start,
            end_date=run.end,
            resolution=request.resolution,
            status=run.status,
            rows_fetched=run.rows_fetched,
            rows_written=run.rows_written,
            rows_skipped=run.rows_skipped,
            errors={"errors": run.errors} if run.errors else None,
            started_at=run.started_at,
            completed_at=run.completed_at,
        )
        session.add(run_record)
    finally:
        await adapter.close()

    return BackfillResponse(
        run_id=str(run.run_id),
        source=run.source,
        status=run.status,
        symbols_count=len(run.symbols),
        rows_fetched=run.rows_fetched,
        rows_written=run.rows_written,
        rows_skipped=run.rows_skipped,
        started_at=run.started_at.isoformat(),
        completed_at=run.completed_at.isoformat() if run.completed_at else None,
    )


@router.get("/runs/{run_id}", response_model=BackfillResponse, summary="Get run status")
async def get_run(
    run_id: str,
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
) -> BackfillResponse:
    """Get the status of a previous ingestion run."""
    # Check in-memory cache first (for active runs)
    run = _runs.get(run_id)
    if run:
        return BackfillResponse(
            run_id=str(run.run_id),
            source=run.source,
            status=run.status,
            symbols_count=len(run.symbols),
            rows_fetched=run.rows_fetched,
            rows_written=run.rows_written,
            rows_skipped=run.rows_skipped,
            started_at=run.started_at.isoformat(),
            completed_at=run.completed_at.isoformat() if run.completed_at else None,
        )

    # Fall back to DB
    result = await session.execute(
        select(IngestionRunRecord).where(IngestionRunRecord.run_id == run_id)
    )
    record = result.scalar_one_or_none()
    if not record:
        raise NotFoundError(f"Run {run_id} not found", code="astraeus.md.run_not_found")

    symbols_list = record.symbols.get("symbols", []) if record.symbols else []
    return BackfillResponse(
        run_id=str(record.run_id),
        source=record.source,
        status=record.status,
        symbols_count=len(symbols_list),
        rows_fetched=record.rows_fetched,
        rows_written=record.rows_written,
        rows_skipped=record.rows_skipped,
        started_at=record.started_at.isoformat(),
        completed_at=record.completed_at.isoformat() if record.completed_at else None,
    )


@router.get("/lineage", response_model=list[LineageEntry], summary="Query data lineage")
async def get_lineage(
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
    table: str = Query(default="market_bars_raw", description="Target table"),
    symbol: str | None = Query(default=None, description="Filter by symbol"),
    limit: int = Query(default=50, le=500),
) -> list[LineageEntry]:
    """Query lineage records for a specific table and optional symbol filter."""
    query = select(DataLineage).where(DataLineage.target_table == table)

    if symbol:
        query = query.where(DataLineage.target_pk["symbol"].astext == symbol)

    query = query.order_by(DataLineage.written_at.desc()).limit(limit)
    result = await session.execute(query)
    rows = result.scalars().all()

    return [
        LineageEntry(
            target_table=row.target_table,
            target_pk=row.target_pk,
            source=row.source,
            source_endpoint=row.source_endpoint,
            source_response_hash=row.source_response_hash.hex(),
            source_response_uri=row.source_response_uri,
            schema_version=row.schema_version,
            ingest_run_id=str(row.ingest_run_id),
            written_at=row.written_at.isoformat(),
        )
        for row in rows
    ]


@router.get("/gaps", response_model=list[GapEntry], summary="List data gaps")
async def get_gaps(
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
    symbol: str | None = Query(default=None),
    resolved: bool = Query(default=False, description="Include resolved gaps"),
    limit: int = Query(default=100, le=1000),
) -> list[GapEntry]:
    """List detected data gaps, optionally filtered by symbol."""
    query = select(DataGap)

    if symbol:
        query = query.where(DataGap.symbol == symbol)
    if not resolved:
        query = query.where(DataGap.resolved_at.is_(None))

    query = query.order_by(DataGap.detected_at.desc()).limit(limit)
    result = await session.execute(query)
    rows = result.scalars().all()

    return [
        GapEntry(
            symbol=row.symbol,
            resolution=row.resolution,
            expected_ts=row.expected_ts.isoformat(),
            detected_at=row.detected_at.isoformat(),
            resolved_at=row.resolved_at.isoformat() if row.resolved_at else None,
        )
        for row in rows
    ]


@router.get("/bars", response_model=list[BarEntry], summary="Query stored bars")
async def get_bars(
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
    symbol: str = Query(..., description="Ticker symbol"),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    resolution: str = Query(default="1d"),
    source: str | None = Query(default=None),
    limit: int = Query(default=100, le=10000),
) -> list[BarEntry]:
    """Query raw market bars from the database."""
    query = select(MarketBarRaw).where(
        MarketBarRaw.symbol == symbol,
        MarketBarRaw.resolution == resolution,
    )

    if start:
        query = query.where(
            MarketBarRaw.ts >= datetime(start.year, start.month, start.day, tzinfo=UTC)
        )
    if end:
        query = query.where(
            MarketBarRaw.ts <= datetime(end.year, end.month, end.day, 23, 59, 59, tzinfo=UTC)
        )
    if source:
        query = query.where(MarketBarRaw.source == source)

    query = query.order_by(MarketBarRaw.ts).limit(limit)
    result = await session.execute(query)
    rows = result.scalars().all()

    return [
        BarEntry(
            symbol=row.symbol,
            ts=row.ts.isoformat(),
            resolution=row.resolution,
            open=str(row.open),
            high=str(row.high),
            low=str(row.low),
            close=str(row.close),
            volume=row.volume,
            vwap=str(row.vwap) if row.vwap else None,
            source=row.source,
        )
        for row in rows
    ]


# --- DLQ Endpoints ---


class DLQEntryResponse(BaseModel):
    dlq_id: str | None
    original_topic: str | None
    original_key: str | None
    error_type: str | None = None
    error_message: str | None = None
    source: str | None
    run_id: str | None
    attempt_count: int | None = None
    failed_at: str | None
    published_at: str | None = None


@router.get("/dlq", response_model=list[DLQEntryResponse], summary="List DLQ entries")
async def get_dlq(
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
    source: str | None = Query(default=None, description="Filter by source"),
    limit: int = Query(default=50, le=500),
) -> list[DLQEntryResponse]:
    """List dead letter queue entries for failed ingestion records."""
    entries = await get_dlq_entries(session, limit=limit, source=source)

    return [
        DLQEntryResponse(
            dlq_id=entry.get("dlq_id"),
            original_topic=entry.get("original_topic"),
            original_key=entry.get("original_key"),
            error_type=(
                entry.get("error", {}).get("type") if isinstance(entry.get("error"), dict) else None
            ),
            error_message=(
                entry.get("error", {}).get("message")
                if isinstance(entry.get("error"), dict)
                else None
            ),
            source=entry.get("source"),
            run_id=entry.get("run_id"),
            attempt_count=entry.get("attempt_count"),
            failed_at=entry.get("failed_at"),
            published_at=entry.get("published_at"),
        )
        for entry in entries
    ]


# --- Replay Endpoint ---


class ReplayRequest(BaseModel):
    source: str = Field(..., description="Data source to replay")
    symbol: str | None = Field(default=None, description="Filter to a single symbol")
    start: date = Field(..., description="Start date (inclusive)")
    end: date = Field(..., description="End date (inclusive)")
    resolution: str = Field(default="1d", description="Bar resolution")
    dry_run: bool = Field(default=False, description="If true, count only without replaying")


class ReplayResponse(BaseModel):
    rows_found: int
    rows_replayed: int
    topic: str
    dry_run: bool


@router.post("/replay", response_model=ReplayResponse, summary="Replay data from outbox")
async def replay(
    request: ReplayRequest,
    session: DbSession,
    user: Annotated[Principal, Depends(require_role(Role.OPERATOR, Role.SERVICE))],
) -> ReplayResponse:
    """Re-emit raw rows into the outbox for a given source and date window.

    This is the API equivalent of `scripts/md-replay.py`. Rows are re-inserted
    into the outbox table; the relay will publish them to Redpanda.
    """
    import json as _json

    from sqlalchemy import func as _func

    # Determine topic
    if request.resolution in ("1m", "5m", "15m"):
        topic = "md.equity.minute.v1"
    else:
        topic = "md.equity.daily.v1"

    # Build base query
    base_where = [
        MarketBarRaw.source == request.source,
        MarketBarRaw.resolution == request.resolution,
        MarketBarRaw.ts
        >= datetime(request.start.year, request.start.month, request.start.day, tzinfo=UTC),
        MarketBarRaw.ts
        <= datetime(request.end.year, request.end.month, request.end.day, 23, 59, 59, tzinfo=UTC),
    ]
    if request.symbol:
        base_where.append(MarketBarRaw.symbol == request.symbol)

    # Count
    count_result = await session.execute(
        select(_func.count()).select_from(MarketBarRaw).where(*base_where)
    )
    rows_found = count_result.scalar_one()

    if request.dry_run or rows_found == 0:
        return ReplayResponse(
            rows_found=rows_found,
            rows_replayed=0,
            topic=topic,
            dry_run=request.dry_run,
        )

    # Fetch and re-insert into outbox
    from astraeus_marketdata.models import Outbox as _Outbox

    result = await session.execute(
        select(MarketBarRaw).where(*base_where).order_by(MarketBarRaw.ts, MarketBarRaw.symbol)
    )
    rows = result.scalars().all()

    rows_replayed = 0
    for row in rows:
        outbox_payload = _json.dumps(
            {
                "symbol": row.symbol,
                "ts": row.ts.isoformat(),
                "resolution": row.resolution,
                "open": str(row.open),
                "high": str(row.high),
                "low": str(row.low),
                "close": str(row.close),
                "volume": row.volume,
                "source": row.source,
                "run_id": str(row.ingest_run_id),
                "replay": True,
            }
        ).encode()

        session.add(
            _Outbox(
                topic=topic,
                key=row.symbol.encode(),
                payload=outbox_payload,
                headers={
                    "source": row.source,
                    "run_id": str(row.ingest_run_id),
                    "replay": "true",
                },
            )
        )
        rows_replayed += 1

    await session.flush()

    return ReplayResponse(
        rows_found=rows_found,
        rows_replayed=rows_replayed,
        topic=topic,
        dry_run=False,
    )


# --- Runs List Endpoint ---


@router.get("/runs", response_model=list[BackfillResponse], summary="List recent runs")
async def list_runs(
    session: DbSession,
    user: Annotated[Principal, Depends(get_current_user)],
    source: str | None = Query(default=None, description="Filter by source"),
    status: str | None = Query(default=None, description="Filter by status"),
    limit: int = Query(default=20, le=100),
) -> list[BackfillResponse]:
    """List recent ingestion runs, newest first."""
    query = select(IngestionRunRecord)

    if source:
        query = query.where(IngestionRunRecord.source == source)
    if status:
        query = query.where(IngestionRunRecord.status == status)

    query = query.order_by(IngestionRunRecord.started_at.desc()).limit(limit)
    result = await session.execute(query)
    records = result.scalars().all()

    return [
        BackfillResponse(
            run_id=str(r.run_id),
            source=r.source,
            status=r.status,
            symbols_count=len(r.symbols.get("symbols", [])) if r.symbols else 0,
            rows_fetched=r.rows_fetched,
            rows_written=r.rows_written,
            rows_skipped=r.rows_skipped,
            started_at=r.started_at.isoformat(),
            completed_at=r.completed_at.isoformat() if r.completed_at else None,
        )
        for r in records
    ]
