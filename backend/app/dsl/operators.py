"""Condition evaluator for the Strategy DSL.

Evaluates entry/exit conditions against market data dictionaries.
"""
from app.dsl.schema import ComparisonOperator, EntryCondition, ExitCondition, ExitType


def evaluate_comparison(actual: float, operator: ComparisonOperator, target: float) -> bool:
    """Evaluate a single comparison."""
    match operator:
        case ComparisonOperator.LT:
            return actual < target
        case ComparisonOperator.LTE:
            return actual <= target
        case ComparisonOperator.GT:
            return actual > target
        case ComparisonOperator.GTE:
            return actual >= target
        case ComparisonOperator.EQ:
            return actual == target
        case ComparisonOperator.NEQ:
            return actual != target
    return False


def evaluate_entry_conditions(conditions: list[EntryCondition], market_data: dict) -> bool:
    """Evaluate all entry conditions against market data. All must pass (AND logic)."""
    for condition in conditions:
        field_value = market_data.get(condition.field.value)
        if field_value is None:
            return False
        if not evaluate_comparison(field_value, condition.operator, condition.value):
            return False
    return True


def evaluate_exit_conditions(
    conditions: list[ExitCondition],
    current_price: float,
    avg_entry_price: float,
    position_age_hours: float = 0,
    peak_price: float | None = None,
) -> tuple[bool, str | None]:
    """Evaluate exit conditions. Returns (should_exit, reason).

    Any single exit condition triggering is enough to exit (OR logic).
    """
    for condition in conditions:
        match condition.type:
            case ExitType.TAKE_PROFIT:
                if current_price >= condition.value:
                    return True, f"Take profit at {condition.value}"
            case ExitType.STOP_LOSS:
                if current_price <= condition.value:
                    return True, f"Stop loss at {condition.value}"
            case ExitType.TRAILING_STOP:
                if peak_price is not None:
                    trail_price = peak_price * (1 - condition.value)
                    if current_price <= trail_price:
                        return True, f"Trailing stop ({condition.value*100}% from peak {peak_price})"
            case ExitType.TIME_LIMIT_HOURS:
                if position_age_hours >= condition.value:
                    return True, f"Time limit reached ({condition.value}h)"
    return False, None
