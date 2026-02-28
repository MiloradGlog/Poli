"""Strategy DSL Pydantic models.

The LLM converts natural language strategies into this structured format.
The strategy engine then evaluates these conditions against live market data.
"""
from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field


class ComparisonOperator(str, Enum):
    LT = "lt"
    LTE = "lte"
    GT = "gt"
    GTE = "gte"
    EQ = "eq"
    NEQ = "neq"


class ConditionField(str, Enum):
    YES_PRICE = "yes_price"
    NO_PRICE = "no_price"
    VOLUME_24H = "volume_24h"
    VOLUME_TOTAL = "volume_total"
    LIQUIDITY = "liquidity"
    SPREAD = "spread"
    PRICE_CHANGE_24H = "price_change_24h"


class ExitType(str, Enum):
    TAKE_PROFIT = "take_profit"
    STOP_LOSS = "stop_loss"
    TRAILING_STOP = "trailing_stop"
    TIME_LIMIT_HOURS = "time_limit_hours"


class Side(str, Enum):
    YES = "YES"
    NO = "NO"


class MarketFilter(BaseModel):
    """Filters to select which markets to consider."""
    tags: list[str] | None = Field(None, description="Category tags to filter by (e.g., 'politics', 'crypto')")
    min_volume_24h: float | None = Field(None, description="Minimum 24h volume in USD")
    min_liquidity: float | None = Field(None, description="Minimum liquidity in USD")
    active: bool = Field(True, description="Only active/open markets")
    search_query: str | None = Field(None, description="Text search in market title/description")


class EntryCondition(BaseModel):
    """A single condition that must be met to enter a position."""
    field: ConditionField
    operator: ComparisonOperator
    value: float


class ExitCondition(BaseModel):
    """A condition that triggers exiting a position."""
    type: ExitType
    value: float = Field(description="Threshold value (price for TP/SL, hours for time limit)")


class TradeAction(BaseModel):
    """What to do when conditions are met."""
    side: Side = Field(description="Buy YES or NO tokens")
    amount_usd: float = Field(gt=0, description="Amount to spend in USD per trade")


class RiskLimits(BaseModel):
    """Risk management parameters."""
    max_position_per_market_usd: float = Field(default=100.0, gt=0)
    max_total_exposure_usd: float = Field(default=1000.0, gt=0)
    max_markets: int = Field(default=20, gt=0)


class Schedule(BaseModel):
    """How often the bot should evaluate."""
    interval_minutes: int = Field(default=5, ge=1, le=1440)


class StrategyDSL(BaseModel):
    """Complete strategy definition in structured DSL format.

    This is what the LLM outputs from natural language input.
    The strategy engine evaluates this against live market data.
    """
    name: str = Field(description="Short descriptive name for the strategy")
    description: str = Field(description="Human-readable description of what this strategy does")
    market_filter: MarketFilter = Field(default_factory=MarketFilter)
    entry_conditions: list[EntryCondition] = Field(min_length=1, description="ALL conditions must be true to enter (AND logic)")
    exit_conditions: list[ExitCondition] = Field(default_factory=list)
    action: TradeAction
    risk: RiskLimits = Field(default_factory=RiskLimits)
    schedule: Schedule = Field(default_factory=Schedule)
