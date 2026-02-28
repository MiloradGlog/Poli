"""Pydantic request/response schemas for the API."""
from datetime import datetime
from pydantic import BaseModel, Field
from app.dsl.schema import StrategyDSL


# ── Strategy ──
class ParseRequest(BaseModel):
    natural_language: str = Field(min_length=10)


class ParseResponse(BaseModel):
    dsl: StrategyDSL
    warnings: list[str] = []


class StrategyCreate(BaseModel):
    name: str
    description: str = ""
    natural_language: str = ""
    dsl: StrategyDSL


class StrategyUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    dsl: StrategyDSL | None = None
    status: str | None = None


class StrategyResponse(BaseModel):
    id: str
    name: str
    description: str
    natural_language: str
    dsl: StrategyDSL
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Bot ──
class BotCreate(BaseModel):
    name: str
    strategy_id: str
    interval_minutes: int = 5


class BotResponse(BaseModel):
    id: str
    name: str
    strategy_id: str
    status: str
    interval_minutes: int
    last_run_at: datetime | None
    error_message: str | None
    created_at: datetime
    strategy: StrategyResponse | None = None

    model_config = {"from_attributes": True}


class BotAction(BaseModel):
    action: str  # start, stop, pause


# ── Portfolio ──
class PositionResponse(BaseModel):
    id: str
    market_id: str
    condition_id: str
    token_id: str
    outcome: str
    size: float
    avg_price: float
    current_price: float = 0.0
    value: float = 0.0
    unrealized_pnl: float = 0.0
    market_title: str


class PortfolioResponse(BaseModel):
    total_value: float
    cash_balance: float
    positions_value: float
    pnl: float
    pnl_pct: float
    positions: list[PositionResponse]


class TradeResponse(BaseModel):
    id: str
    bot_id: str | None
    market_id: str
    condition_id: str
    outcome: str
    side: str
    size: float
    price: float
    cost: float
    market_title: str
    executed_at: datetime

    model_config = {"from_attributes": True}


class SnapshotResponse(BaseModel):
    id: str
    total_value: float
    cash_balance: float
    positions_value: float
    pnl: float
    timestamp: datetime

    model_config = {"from_attributes": True}
