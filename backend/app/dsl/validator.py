"""Validates StrategyDSL instances for logical consistency."""
from app.dsl.schema import StrategyDSL, ExitType


def validate_strategy(dsl: StrategyDSL) -> list[str]:
    """Validate a strategy DSL and return list of warning messages."""
    warnings = []

    if dsl.action.amount_usd > dsl.risk.max_position_per_market_usd:
        warnings.append(
            f"Trade amount (${dsl.action.amount_usd}) exceeds max position per market (${dsl.risk.max_position_per_market_usd})"
        )

    if dsl.action.amount_usd > dsl.risk.max_total_exposure_usd:
        warnings.append(
            f"Trade amount (${dsl.action.amount_usd}) exceeds max total exposure (${dsl.risk.max_total_exposure_usd})"
        )

    # Check for conflicting exit conditions
    tp_values = [c.value for c in dsl.exit_conditions if c.type == ExitType.TAKE_PROFIT]
    sl_values = [c.value for c in dsl.exit_conditions if c.type == ExitType.STOP_LOSS]
    if tp_values and sl_values:
        if min(tp_values) <= max(sl_values):
            warnings.append("Take profit target is at or below stop loss level")

    if not dsl.exit_conditions:
        warnings.append("No exit conditions defined — positions will only close manually")

    return warnings
