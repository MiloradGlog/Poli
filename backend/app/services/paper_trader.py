"""Paper trading engine — simulates market order execution against real order books."""
import logging
from sqlalchemy.orm import Session
from app.models.portfolio import PaperPortfolio, Position, Trade
from app.services.market_data import fetch_orderbook

logger = logging.getLogger(__name__)


def walk_book(
    levels: list[dict[str, float]],
    amount_usd: float,
) -> tuple[float, float]:
    """Walk an order book to simulate a market order fill.

    Returns (avg_price, total_size) using VWAP across levels.
    """
    remaining = amount_usd
    total_size = 0.0
    total_cost = 0.0

    for level in levels:
        price = level["price"]
        available_size = level["size"]
        available_cost = price * available_size

        if available_cost >= remaining:
            fill_size = remaining / price
            total_size += fill_size
            total_cost += remaining
            remaining = 0
            break
        else:
            total_size += available_size
            total_cost += available_cost
            remaining -= available_cost

    if total_size == 0:
        return 0.0, 0.0

    avg_price = total_cost / total_size
    return avg_price, total_size


async def execute_paper_buy(
    db: Session,
    portfolio: PaperPortfolio,
    market_id: str,
    condition_id: str,
    token_id: str,
    outcome: str,
    amount_usd: float,
    market_title: str = "",
    bot_id: str | None = None,
) -> Trade | None:
    """Execute a simulated buy order by walking the real order book."""
    if amount_usd > portfolio.cash_balance:
        logger.warning(f"Insufficient balance: need ${amount_usd}, have ${portfolio.cash_balance}")
        return None

    try:
        book = await fetch_orderbook(token_id)
    except Exception as e:
        logger.error(f"Failed to fetch order book for {token_id}: {e}")
        return None

    asks = sorted(book.get("asks", []), key=lambda x: x["price"])
    if not asks:
        logger.warning(f"No asks available for {token_id}")
        return None

    avg_price, total_size = walk_book(asks, amount_usd)
    if total_size == 0:
        logger.warning(f"Could not fill order for {token_id}")
        return None

    actual_cost = avg_price * total_size

    # Update portfolio
    portfolio.cash_balance -= actual_cost

    # Update or create position
    position = db.query(Position).filter(
        Position.portfolio_id == portfolio.id,
        Position.token_id == token_id,
    ).first()

    if position:
        new_size = position.size + total_size
        position.avg_price = (position.avg_price * position.size + avg_price * total_size) / new_size
        position.size = new_size
    else:
        position = Position(
            portfolio_id=portfolio.id,
            market_id=market_id,
            condition_id=condition_id,
            token_id=token_id,
            outcome=outcome,
            size=total_size,
            avg_price=avg_price,
            market_title=market_title,
        )
        db.add(position)

    # Record trade
    trade = Trade(
        portfolio_id=portfolio.id,
        bot_id=bot_id,
        market_id=market_id,
        condition_id=condition_id,
        token_id=token_id,
        outcome=outcome,
        side="buy",
        size=total_size,
        price=avg_price,
        cost=actual_cost,
        market_title=market_title,
    )
    db.add(trade)
    db.commit()

    logger.info(f"Paper BUY: {total_size:.4f} {outcome} @ ${avg_price:.4f} = ${actual_cost:.2f}")
    return trade


async def execute_paper_sell(
    db: Session,
    portfolio: PaperPortfolio,
    position: Position,
    amount_size: float | None = None,
    bot_id: str | None = None,
) -> Trade | None:
    """Execute a simulated sell order."""
    sell_size = amount_size or position.size
    if sell_size > position.size:
        sell_size = position.size

    try:
        book = await fetch_orderbook(position.token_id)
    except Exception as e:
        logger.error(f"Failed to fetch order book for {position.token_id}: {e}")
        return None

    bids = sorted(book.get("bids", []), key=lambda x: x["price"], reverse=True)
    if not bids:
        logger.warning(f"No bids available for {position.token_id}")
        return None

    # For selling, we walk bids
    avg_price, filled_size = walk_book(bids, sell_size * bids[0]["price"])
    if filled_size == 0:
        return None

    actual_sell_size = min(filled_size, sell_size)
    proceeds = avg_price * actual_sell_size

    # Update portfolio
    portfolio.cash_balance += proceeds
    position.size -= actual_sell_size
    if position.size <= 0.001:
        db.delete(position)

    trade = Trade(
        portfolio_id=portfolio.id,
        bot_id=bot_id,
        market_id=position.market_id,
        condition_id=position.condition_id,
        token_id=position.token_id,
        outcome=position.outcome,
        side="sell",
        size=actual_sell_size,
        price=avg_price,
        cost=proceeds,
        market_title=position.market_title,
    )
    db.add(trade)
    db.commit()

    logger.info(f"Paper SELL: {actual_sell_size:.4f} {position.outcome} @ ${avg_price:.4f} = ${proceeds:.2f}")
    return trade
