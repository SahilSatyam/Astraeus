from astraeus_domain.ids import RunId, StrategyId, Symbol


def test_typed_ids_are_strings_at_runtime() -> None:
    sym = Symbol("AAPL")
    assert sym == "AAPL"
    assert isinstance(sym, str)


def test_typed_ids_are_distinct_to_type_checker() -> None:
    # At runtime NewType is identity; this test mainly documents intent.
    # mypy --strict catches mixing StrategyId where RunId is expected
    # (string-equality check is fine at runtime even though the types differ).
    strat: str = StrategyId("strat_1")
    run: str = RunId("run_1")
    assert strat != run
