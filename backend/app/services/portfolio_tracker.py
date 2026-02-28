"""Portfolio tracking — P&L calculation and snapshots."""
import logging
from sqlalchemy.orm import Session
from app.models.portfolio import PaperPortfolio, Position, PortfolioSnapshot
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def calculate_portfolio_value(
    db: Session,
    portfolio: PaperPortfolio,
) -> dict:
    """Calculate current portfolio value using latest market prices."""
    positions = db.query(Position).filter(Position.portfolio_id == portfolio.id).all()

    positions_value = 0.0
    position_details = []

    for position in positions:
        # Use last known avg_price as estimate; in a real scenario we'd fetch live prices
        try:
            from app.services.market_data import fetch_market
            market = await fetch_market(position.condition_id)
            if market:
                outcome_prices = market.get("outcomePrices", [])
                if position.outcome == "YES" and len(outcome_prices) > 0:
                    current_price = float(outcome_prices[0])
                elif position.outcome == "NO" and len(outcome_prices) > 1:
                    current_price = float(outcome_prices[1])
                else:
                    current_price = position.avg_price
            else:
                current_price = position.avg_price
        except Exception:
            current_price = position.avg_price

        position_value = position.size * current_price
        positions_value += position_value
        unrealized_pnl = (current_price - position.avg_price) * position.size

        position_details.append({
            "id": position.id,
            "market_id": position.market_id,
            "condition_id": position.condition_id,
            "token_id": position.token_id,
            "outcome": position.outcome,
            "size": position.size,
            "avg_price": position.avg_price,
            "current_price": current_price,
            "value": position_value,
            "unrealized_pnl": unrealized_pnl,
            "market_title": position.market_title,
        })

    total_value = portfolio.cash_balance + positions_value
    pnl = total_value - settings.initial_balance

    return {
        "total_value": total_value,
        "cash_balance": portfolio.cash_balance,
        "positions_value": positions_value,
        "pnl": pnl,
        "pnl_pct": (pnl / settings.initial_balance) * 100 if settings.initial_balance > 0 else 0,
        "positions": position_details,
    }


async def take_snapshot(db: Session, portfolio: PaperPortfolio) -> PortfolioSnapshot:
    """Take a snapshot of the portfolio's current value."""
    value_data = await calculate_portfolio_value(db, portfolio)

    snapshot = PortfolioSnapshot(
        portfolio_id=portfolio.id,
        total_value=value_data["total_value"],
        cash_balance=value_data["cash_balance"],
        positions_value=value_data["positions_value"],
        pnl=value_data["pnl"],
    )
    db.add(snapshot)
    db.commit()
    return snapshot
