"""Runtime validation tests for all astraeus_contracts Pydantic models (E01-REQ-08)."""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import astraeus_contracts
import pytest
from astraeus_contracts.altdata import (
    DocumentIngestedEvent,
    DocumentProcessedEvent,
    SentimentFeatureEvent,
)
from astraeus_contracts.health import (
    HealthResponse,
    ReadinessCheck,
    ReadinessResponse,
    VersionResponse,
)
from astraeus_contracts.marketdata import (
    AssetClass,
    BarEvent,
    CorporateActionEvent,
    CorporateActionType,
    DataSource,
    DLQEvent,
    FundamentalEvent,
    MacroEvent,
    Resolution,
    TickEvent,
    validate_event,
)
from astraeus_contracts.portfolio import (
    AttributionResult,
    ClusterReport,
    ConstraintDiag,
    CovarianceMethod,
    FailedCheck,
    FallbackAction,
    OptimizerType,
    PortfolioStatus,
    PortfolioWeight,
    RiskRejection,
    RiskReport,
    ScenarioName,
    ScenarioResult,
    TargetPortfolio,
)
from astraeus_contracts.problem import ProblemDetails
from astraeus_contracts.signals import BacktestMetricsContract, SignalEvent
from pydantic import BaseModel


def _discover_contract_models() -> list[type[BaseModel]]:
    models: list[type[BaseModel]] = []
    for mod_info in pkgutil.walk_packages(
        astraeus_contracts.__path__, prefix=f"{astraeus_contracts.__name__}."
    ):
        module = importlib.import_module(mod_info.name)
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, BaseModel)
                and obj is not BaseModel
                and obj.__module__ == module.__name__
            ):
                models.append(obj)
    return models


@pytest.mark.unit
def test_all_contract_models_are_pydantic_complete() -> None:
    models = _discover_contract_models()
    assert len(models) >= 24
    for model in models:
        model.model_rebuild(force=True)
        assert model.__pydantic_complete__ is True, f"{model.__name__} is incomplete"
        schema = model.model_json_schema()
        assert "properties" in schema


@pytest.mark.unit
def test_marketdata_and_signal_models_validate_payloads() -> None:
    now = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    run_id = str(uuid4())

    bar = BarEvent.model_validate(
        {
            "symbol": "AAPL",
            "ts": now.isoformat(),
            "resolution": Resolution.DAY_1.value,
            "open": "190.12345678",
            "high": "195.00000000",
            "low": "189.50000000",
            "close": "194.25000000",
            "volume": 1_000_000,
            "vwap": "192.10000000",
            "trades": 5000,
            "source": DataSource.YAHOO.value,
            "run_id": run_id,
        }
    )
    assert bar.ts.tzinfo is not None
    assert bar.close == Decimal("194.25000000")

    fundamental = FundamentalEvent.model_validate(
        {
            "symbol": "AAPL",
            "report_date": now.isoformat(),
            "period": "FY",
            "metric_name": "revenue",
            "value": "385000000000",
            "source": DataSource.ALPHAVANTAGE.value,
            "run_id": run_id,
        }
    )
    assert fundamental.value == Decimal("385000000000")

    macro = MacroEvent.model_validate(
        {
            "series_id": "DGS10",
            "ts": now.isoformat(),
            "value": "4.25",
            "run_id": run_id,
        }
    )
    assert macro.value == Decimal("4.25")

    corp = CorporateActionEvent.model_validate(
        {
            "symbol": "AAPL",
            "action_type": CorporateActionType.SPLIT.value,
            "ex_date": "2026-08-31",
            "ratio": "4.0",
            "source": DataSource.POLYGON.value,
            "run_id": run_id,
        }
    )
    assert corp.ratio == Decimal("4.0")

    tick = TickEvent.model_validate(
        {
            "symbol": "MSFT",
            "ts": now.isoformat(),
            "price": "420.50000000",
            "size": 100,
            "source": DataSource.ALPACA.value,
            "run_id": run_id,
        }
    )
    assert tick.price == Decimal("420.50000000")

    dlq = DLQEvent.model_validate(
        {
            "dlq_id": str(uuid4()),
            "original_topic": "md.equity.daily.v1",
            "payload": {"symbol": "BAD"},
            "error_type": "ValidationError",
            "error_message": "bad payload",
            "source": DataSource.YAHOO.value,
            "failed_at": now.isoformat(),
        }
    )
    assert dlq.failed_at.year == 2026

    signal = SignalEvent.model_validate(
        {
            "ts": "2026-12-05",
            "symbol": "AAPL",
            "strategy_id": str(uuid4()),
            "run_hash": "abc123",
            "raw_score": 1.25,
            "ranked_score": 0.8,
            "target_weight": 0.1,
            "confidence": 0.9,
        }
    )
    assert signal.ts == date(2026, 12, 5)
    assert AssetClass.EQUITY == "equity"

    validated = validate_event(
        "md.equity.daily.v1",
        {
            "symbol": "AAPL",
            "ts": now.isoformat(),
            "resolution": "1d",
            "open": "100",
            "high": "101",
            "low": "99",
            "close": "100.5",
            "source": "yahoo",
            "run_id": run_id,
        },
    )
    assert isinstance(validated, BarEvent)


@pytest.mark.unit
def test_remaining_contract_models_validate_payloads() -> None:
    now = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    uid = str(uuid4())

    BacktestMetricsContract.model_validate(
        {
            "annualized_return": 0.12,
            "annualized_vol": 0.15,
            "sharpe": 0.8,
            "sortino": 1.1,
            "calmar": 0.6,
            "max_drawdown": -0.2,
            "max_dd_duration_days": 45,
            "var_95": -0.02,
            "cvar_95": -0.03,
            "hit_ratio": 0.55,
            "profit_factor": 1.4,
            "turnover_annual": 2.0,
            "total_cost_bps": 10.0,
            "total_trades": 120,
            "total_days": 252,
            "final_equity": 112000.0,
        }
    )
    DocumentIngestedEvent.model_validate(
        {
            "doc_id": uid,
            "source": "edgar",
            "source_doc_id": "0001",
            "body_uri": "s3://bucket/doc",
            "publish_ts": now.isoformat(),
            "run_id": uid,
        }
    )
    DocumentProcessedEvent.model_validate({"doc_id": uid, "n_chunks": 3, "n_entities": 2})
    SentimentFeatureEvent.model_validate(
        {
            "ticker": "AAPL",
            "date": "2026-12-05",
            "avg_score": 0.4,
            "n_documents": 5,
            "available_at": now.isoformat(),
        }
    )

    weight = PortfolioWeight.model_validate({"symbol": "AAPL", "weight": "0.5"})
    scenario = ScenarioResult.model_validate(
        {
            "scenario_name": ScenarioName.GFC_2008.value,
            "scenario_version": "v1",
            "total_pnl_pct": "-0.35",
            "factor_contributions": {"mkt": "-0.30"},
            "asset_contributions": {"AAPL": "-0.35"},
        }
    )
    cluster = ClusterReport.model_validate(
        {
            "max_cluster_weight": "0.5",
            "herfindahl_index": "0.25",
            "effective_n_bets": "4.0",
            "cluster_assignments": {"AAPL": 0},
        }
    )
    diag = ConstraintDiag.model_validate(
        {
            "constraint_name": "max_weight",
            "satisfied": True,
            "shadow_price": 0.0,
            "slack": 0.1,
            "diagnostic": {},
        }
    )
    failed = FailedCheck.model_validate(
        {"check_name": "var_limit", "threshold": 0.05, "actual_value": 0.07}
    )
    TargetPortfolio.model_validate(
        {
            "portfolio_id": uid,
            "strategy_id": "strat-1",
            "as_of_ts": now.isoformat(),
            "nav": "1000000.00",
            "weights": [weight.model_dump()],
            "status": PortfolioStatus.PASSED.value,
            "optimizer": OptimizerType.MVO.value,
            "optimizer_config_hash": "h1",
            "constraint_set_hash": "h2",
            "covariance_estimator": CovarianceMethod.LEDOIT_WOLF.value,
            "expected_return_source": "signals",
            "risk_report_id": uid,
            "created_at": now.isoformat(),
        }
    )
    RiskReport.model_validate(
        {
            "report_id": uid,
            "portfolio_id": uid,
            "as_of_ts": now.isoformat(),
            "var_95_hist": "0.02",
            "var_99_hist": "0.03",
            "cvar_95_hist": "0.025",
            "cvar_99_hist": "0.04",
            "var_95_param": "0.02",
            "cvar_95_param": "0.025",
            "var_95_mc": "0.021",
            "cvar_95_mc": "0.026",
            "stress_scenarios": [scenario.model_dump()],
            "cluster_concentration": cluster.model_dump(),
            "sector_exposure": {"Tech": "1.0"},
            "factor_exposure": {"mkt": "1.0"},
            "beta": "1.0",
            "effective_n_bets": "4.0",
            "liquidity_5day_pct": "1.0",
            "constraint_diagnostics": [diag.model_dump()],
            "policy_version": "v1",
        }
    )
    RiskRejection.model_validate(
        {
            "rejection_id": uid,
            "portfolio_id": uid,
            "signal_batch_id": uid,
            "strategy_id": "strat-1",
            "as_of_ts": now.isoformat(),
            "optimizer": OptimizerType.CVAR.value,
            "policy_version": "v1",
            "failed_checks": [failed.model_dump()],
            "full_report_id": uid,
            "fallback_action": FallbackAction.CASH.value,
            "created_at": now.isoformat(),
        }
    )
    AttributionResult.model_validate(
        {
            "run_id": uid,
            "portfolio_id": uid,
            "as_of_ts": now.isoformat(),
            "method": "factor_ff5_mom",
            "total_pnl_bps": "12.5",
            "factor_pnl": {"mkt": "10.0"},
            "idio_pnl_bps": "2.5",
            "sector_pnl": {"Tech": "12.5"},
            "created_at": now.isoformat(),
        }
    )
    HealthResponse.model_validate({"service": "api", "version": "0.1.0"})
    ReadinessResponse.model_validate(
        {
            "status": "ok",
            "service": "api",
            "checks": [ReadinessCheck(name="postgres", healthy=True).model_dump()],
        }
    )
    VersionResponse.model_validate(
        {"service": "api", "version": "0.1.0", "build_time": now.isoformat()}
    )
    ProblemDetails.model_validate(
        {"title": "Forbidden", "status": 403, "code": "astraeus.api.read_only_demo"}
    )
