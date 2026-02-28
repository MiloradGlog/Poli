"""Tests for DSL schema, operators, and validator."""
import pytest
from app.dsl.schema import (
    StrategyDSL, EntryCondition, ExitCondition, TradeAction, RiskLimits,
    MarketFilter, Schedule, ComparisonOperator, ConditionField, ExitType, Side,
)
from app.dsl.operators import evaluate_comparison, evaluate_entry_conditions, evaluate_exit_conditions
from app.dsl.validator import validate_strategy


# ── Comparison Operator Tests ──

def test_lt():
    assert evaluate_comparison(0.05, ComparisonOperator.LT, 0.10) is True
    assert evaluate_comparison(0.10, ComparisonOperator.LT, 0.10) is False

def test_gte():
    assert evaluate_comparison(50000, ComparisonOperator.GTE, 50000) is True
    assert evaluate_comparison(49999, ComparisonOperator.GTE, 50000) is False

def test_eq():
    assert evaluate_comparison(0.5, ComparisonOperator.EQ, 0.5) is True
    assert evaluate_comparison(0.5, ComparisonOperator.EQ, 0.6) is False

def test_neq():
    assert evaluate_comparison(0.5, ComparisonOperator.NEQ, 0.6) is True


# ── Entry Condition Tests ──

def test_entry_conditions_all_pass():
    conditions = [
        EntryCondition(field=ConditionField.YES_PRICE, operator=ComparisonOperator.LT, value=0.10),
        EntryCondition(field=ConditionField.VOLUME_24H, operator=ComparisonOperator.GT, value=50000),
    ]
    market_data = {"yes_price": 0.05, "volume_24h": 100000}
    assert evaluate_entry_conditions(conditions, market_data) is True


def test_entry_conditions_one_fails():
    conditions = [
        EntryCondition(field=ConditionField.YES_PRICE, operator=ComparisonOperator.LT, value=0.10),
        EntryCondition(field=ConditionField.VOLUME_24H, operator=ComparisonOperator.GT, value=50000),
    ]
    market_data = {"yes_price": 0.05, "volume_24h": 30000}
    assert evaluate_entry_conditions(conditions, market_data) is False


def test_entry_conditions_missing_field():
    conditions = [
        EntryCondition(field=ConditionField.SPREAD, operator=ComparisonOperator.LT, value=0.05),
    ]
    market_data = {"yes_price": 0.05}
    assert evaluate_entry_conditions(conditions, market_data) is False


# ── Exit Condition Tests ──

def test_take_profit_triggered():
    conditions = [
        ExitCondition(type=ExitType.TAKE_PROFIT, value=0.30),
    ]
    should_exit, reason = evaluate_exit_conditions(conditions, current_price=0.35, avg_entry_price=0.10)
    assert should_exit is True
    assert "Take profit" in reason


def test_take_profit_not_triggered():
    conditions = [
        ExitCondition(type=ExitType.TAKE_PROFIT, value=0.30),
    ]
    should_exit, reason = evaluate_exit_conditions(conditions, current_price=0.20, avg_entry_price=0.10)
    assert should_exit is False


def test_stop_loss_triggered():
    conditions = [
        ExitCondition(type=ExitType.STOP_LOSS, value=0.03),
    ]
    should_exit, reason = evaluate_exit_conditions(conditions, current_price=0.02, avg_entry_price=0.10)
    assert should_exit is True
    assert "Stop loss" in reason


def test_time_limit_triggered():
    conditions = [
        ExitCondition(type=ExitType.TIME_LIMIT_HOURS, value=24),
    ]
    should_exit, reason = evaluate_exit_conditions(
        conditions, current_price=0.10, avg_entry_price=0.10, position_age_hours=25
    )
    assert should_exit is True


def test_trailing_stop():
    conditions = [
        ExitCondition(type=ExitType.TRAILING_STOP, value=0.10),
    ]
    should_exit, _ = evaluate_exit_conditions(
        conditions, current_price=0.80, avg_entry_price=0.50, peak_price=1.0
    )
    # 1.0 * (1 - 0.10) = 0.90, current 0.80 < 0.90 → triggered
    assert should_exit is True


# ── DSL Schema Tests ──

def test_dsl_roundtrip():
    dsl = StrategyDSL(
        name="Test Strategy",
        description="A test",
        entry_conditions=[
            EntryCondition(field=ConditionField.YES_PRICE, operator=ComparisonOperator.LT, value=0.10),
        ],
        action=TradeAction(side=Side.YES, amount_usd=10),
    )
    json_str = dsl.model_dump_json()
    restored = StrategyDSL.model_validate_json(json_str)
    assert restored.name == "Test Strategy"
    assert len(restored.entry_conditions) == 1
    assert restored.action.side == Side.YES


# ── Validator Tests ──

def test_validator_warns_on_amount_exceeding_risk():
    dsl = StrategyDSL(
        name="Risky",
        description="Too much per trade",
        entry_conditions=[
            EntryCondition(field=ConditionField.YES_PRICE, operator=ComparisonOperator.LT, value=0.50),
        ],
        action=TradeAction(side=Side.YES, amount_usd=200),
        risk=RiskLimits(max_position_per_market_usd=50),
    )
    warnings = validate_strategy(dsl)
    assert any("exceeds" in w for w in warnings)


def test_validator_warns_no_exit_conditions():
    dsl = StrategyDSL(
        name="No Exits",
        description="Missing exit conditions",
        entry_conditions=[
            EntryCondition(field=ConditionField.YES_PRICE, operator=ComparisonOperator.LT, value=0.50),
        ],
        action=TradeAction(side=Side.YES, amount_usd=10),
        exit_conditions=[],
    )
    warnings = validate_strategy(dsl)
    assert any("No exit" in w for w in warnings)


def test_validator_warns_tp_below_sl():
    dsl = StrategyDSL(
        name="Bad Exits",
        description="TP below SL",
        entry_conditions=[
            EntryCondition(field=ConditionField.YES_PRICE, operator=ComparisonOperator.LT, value=0.50),
        ],
        action=TradeAction(side=Side.YES, amount_usd=10),
        exit_conditions=[
            ExitCondition(type=ExitType.TAKE_PROFIT, value=0.05),
            ExitCondition(type=ExitType.STOP_LOSS, value=0.10),
        ],
    )
    warnings = validate_strategy(dsl)
    assert any("below stop loss" in w for w in warnings)
