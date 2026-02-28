"""Polymarket API client for market discovery and order book data."""
import json
import logging
from typing import Any
import httpx
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

GAMMA_URL = settings.polymarket_gamma_url
CLOB_URL = settings.polymarket_clob_url


async def fetch_markets(
    limit: int = 50,
    offset: int = 0,
    active: bool = True,
    search: str | None = None,
    tag: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch markets from Polymarket Gamma API."""
    params: dict[str, Any] = {
        "limit": limit,
        "offset": offset,
        "active": active,
        "closed": False,
    }
    if search:
        params["search"] = search
    if tag:
        params["tag"] = tag

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{GAMMA_URL}/markets", params=params)
        resp.raise_for_status()
        markets = resp.json()

    # Parse JSON-encoded string fields
    for market in markets:
        for field in ("outcomePrices", "clobTokenIds", "outcomes"):
            if isinstance(market.get(field), str):
                try:
                    market[field] = json.loads(market[field])
                except (json.JSONDecodeError, TypeError):
                    pass
    return markets


async def fetch_market(condition_id: str) -> dict[str, Any] | None:
    """Fetch a single market by condition ID."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{GAMMA_URL}/markets/{condition_id}")
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        market = resp.json()

    for field in ("outcomePrices", "clobTokenIds", "outcomes"):
        if isinstance(market.get(field), str):
            try:
                market[field] = json.loads(market[field])
            except (json.JSONDecodeError, TypeError):
                pass
    return market


async def fetch_orderbook(token_id: str) -> dict[str, Any]:
    """Fetch order book from Polymarket CLOB API for a token."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{CLOB_URL}/book", params={"token_id": token_id})
        resp.raise_for_status()
        book = resp.json()

    # Parse string prices/sizes to float
    for side in ("bids", "asks"):
        if side in book:
            book[side] = [
                {"price": float(entry["price"]), "size": float(entry["size"])}
                for entry in book[side]
            ]
    return book


async def fetch_events(
    limit: int = 20,
    offset: int = 0,
    active: bool = True,
    tag: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch events from Polymarket Gamma API."""
    params: dict[str, Any] = {
        "limit": limit,
        "offset": offset,
        "active": active,
        "closed": False,
    }
    if tag:
        params["tag"] = tag

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{GAMMA_URL}/events", params=params)
        resp.raise_for_status()
        return resp.json()


def extract_market_data(market: dict[str, Any]) -> dict[str, float]:
    """Extract standardized numeric fields from a market for DSL evaluation."""
    outcome_prices = market.get("outcomePrices", [])
    yes_price = float(outcome_prices[0]) if len(outcome_prices) > 0 else 0.0
    no_price = float(outcome_prices[1]) if len(outcome_prices) > 1 else 0.0

    return {
        "yes_price": yes_price,
        "no_price": no_price,
        "volume_24h": float(market.get("volume24hr", 0) or 0),
        "volume_total": float(market.get("volumeNum", 0) or 0),
        "liquidity": float(market.get("liquidityNum", 0) or 0),
        "spread": abs(yes_price - (1 - no_price)) if outcome_prices else 0.0,
        "price_change_24h": 0.0,  # Not directly available from Gamma API
    }
