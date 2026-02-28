"""Strategy engine — evaluates DSL strategies against live market data."""
import json
import logging
from typing import Any
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.dsl.schema import StrategyDSL, Side
from app.dsl.operators import evaluate_entry_conditions, evaluate_exit_conditions
from app.services.market_data import fetch_markets, extract_market_data
from app.services.paper_trader import execute_paper_buy, execute_paper_sell
from app.models.portfolio import PaperPortfolio, Position

logger = logging.getLogger(__name__)


def matches_market_filter(market: dict[str, Any], dsl: StrategyDSL) -> bool:
    """Check if a market matches the DSL's market_filter."""
    mf = dsl.market_filter

    if mf.active and not market.get("active", False):
        return False

    if mf.min_volume_24h is not None:
        vol = float(market.get("volume24hr", 0) or 0)
        if vol < mf.min_volume_24h:
            return False

    if mf.min_liquidity is not None:
        liq = float(market.get("liquidityNum", 0) or 0)
        if liq < mf.min_liquidity:
            return False

    if mf.tags:
        market_tags = []
        events_data = market.get("events", [])
        if events_data:
            for event in events_data:
                if isinstance(event, dict):
                    market_tags.extend(event.get("tags", []))
        if not any(tag.lower() in [t.lower() for t in market_tags] for tag in mf.tags):
            return False

    if mf.search_query:
        title = (market.get("question", "") or "").lower()
        desc = (market.get("description", "") or "").lower()
        query = mf.search_query.lower()
        if query not in title and query not in desc:
            return False

    return True


async def evaluate_strategy(
    db: Session,
    portfolio: PaperPortfolio,
    dsl: StrategyDSL,
    bot_id: str | None = None,
) -> list[dict[str, Any]]:
    """Evaluate a strategy against live markets and execute paper trades.

    Returns a list of action results (trades made, exits triggered, etc.)
    """
    results: list[dict[str, Any]] = []

    # Check total exposure
    positions = db.query(Position).filter(Position.portfolio_id == portfolio.id).all()
    total_exposure = sum(p.size * p.avg_price for p in positions)
    if total_exposure >= dsl.risk.max_total_exposure_usd:
        logger.info("Max total exposure reached, skipping new entries")
        return results

    # Phase 1: Check exits on existing positions
    for position in positions:
        if not dsl.exit_conditions:
            continue
        # Get current price for this token
        outcome_prices = []
        try:
            from app.services.market_data import fetch_market
            market = await fetch_market(position.condition_id)
            if market:
                outcome_prices = market.get("outcomePrices", [])
        except Exception as e:
            logger.error(f"Failed to fetch market for exit check: {e}")
            continue

        if not outcome_prices:
            continue

        current_price = float(outcome_prices[0]) if position.outcome == "YES" else float(outcome_prices[1])
        age_hours = (datetime.now(timezone.utc) - position.created_at.replace(tzinfo=timezone.utc)).total_seconds() / 3600

        should_exit, reason = evaluate_exit_conditions(
            dsl.exit_conditions,
            current_price,
            position.avg_price,
            age_hours,
        )
        if should_exit:
            trade = await execute_paper_sell(db, portfolio, position, bot_id=bot_id)
            if trade:
                results.append({"action": "exit", "reason": reason, "trade_id": trade.id})

    # Phase 2: Look for new entries
    markets = await fetch_markets(limit=100, search=dsl.market_filter.search_query)
    active_positions = db.query(Position).filter(Position.portfolio_id == portfolio.id).count()

    for market in markets:
        if active_positions >= dsl.risk.max_markets:
            break

        if not matches_market_filter(market, dsl):
            continue

        condition_id = market.get("conditionId", "")

        # Check if we already have a position in this market
        existing = db.query(Position).filter(
            Position.portfolio_id == portfolio.id,
            Position.condition_id == condition_id,
        ).first()
        if existing:
            pos_value = existing.size * existing.avg_price
            if pos_value >= dsl.risk.max_position_per_market_usd:
                continue

        # Extract market data and check entry conditions
        market_data = extract_market_data(market)
        if not evaluate_entry_conditions(dsl.entry_conditions, market_data):
            continue

        # Determine which token to buy
        token_ids = market.get("clobTokenIds", [])
        outcomes = market.get("outcomes", ["Yes", "No"])
        if not token_ids or len(token_ids) < 2:
            continue

        if dsl.action.side == Side.YES:
            token_id = token_ids[0]
            outcome = "YES"
        else:
            token_id = token_ids[1]
            outcome = "NO"

        trade = await execute_paper_buy(
            db=db,
            portfolio=portfolio,
            market_id=market.get("id", ""),
            condition_id=condition_id,
            token_id=token_id,
            outcome=outcome,
            amount_usd=dsl.action.amount_usd,
            market_title=market.get("question", ""),
            bot_id=bot_id,
        )
        if trade:
            results.append({"action": "entry", "market": market.get("question", ""), "trade_id": trade.id})
            active_positions += 1

    return results
