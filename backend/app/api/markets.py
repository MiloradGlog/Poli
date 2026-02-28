"""Market discovery and order book API routes."""
from fastapi import APIRouter, Query, HTTPException
from app.services.market_data import fetch_markets, fetch_market, fetch_orderbook

router = APIRouter()


@router.get("")
async def list_markets(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None),
    tag: str | None = Query(None),
    active: bool = Query(True),
):
    """List markets from Polymarket."""
    try:
        markets = await fetch_markets(
            limit=limit,
            offset=offset,
            active=active,
            search=search,
            tag=tag,
        )
        return markets
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch markets: {e}")


@router.get("/{condition_id}")
async def get_market(condition_id: str):
    """Get a single market by condition ID."""
    market = await fetch_market(condition_id)
    if not market:
        raise HTTPException(status_code=404, detail="Market not found")
    return market


@router.get("/{condition_id}/orderbook")
async def get_orderbook(condition_id: str, token_id: str = Query(...)):
    """Get the order book for a market token."""
    try:
        book = await fetch_orderbook(token_id)
        return book
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch order book: {e}")
