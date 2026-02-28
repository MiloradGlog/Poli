"""Integration tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock


@pytest.fixture
def client():
    """Create a test client with a fresh database."""
    from app.main import app
    from app.database import engine, Base
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@patch("app.api.markets.fetch_markets", new_callable=AsyncMock)
def test_list_markets(mock_fetch, client):
    mock_fetch.return_value = [
        {
            "id": "123",
            "question": "Will it rain?",
            "conditionId": "cond_123",
            "outcomePrices": ["0.65", "0.35"],
            "clobTokenIds": ["token1", "token2"],
            "outcomes": ["Yes", "No"],
            "volume24hr": 50000,
            "liquidityNum": 10000,
            "active": True,
        }
    ]
    resp = client.get("/api/markets")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["question"] == "Will it rain?"


def test_list_strategies_empty(client):
    resp = client.get("/api/strategies")
    assert resp.status_code == 200
    assert resp.json() == []


def test_create_and_list_strategy(client):
    strategy_data = {
        "name": "Test Strategy",
        "description": "A test",
        "natural_language": "buy cheap yes tokens",
        "dsl": {
            "name": "Test Strategy",
            "description": "A test",
            "market_filter": {"active": True},
            "entry_conditions": [
                {"field": "yes_price", "operator": "lt", "value": 0.10}
            ],
            "exit_conditions": [],
            "action": {"side": "YES", "amount_usd": 10},
            "risk": {"max_position_per_market_usd": 100, "max_total_exposure_usd": 1000, "max_markets": 20},
            "schedule": {"interval_minutes": 5},
        },
    }
    resp = client.post("/api/strategies", json=strategy_data)
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Test Strategy"
    strategy_id = data["id"]

    # List should include it
    resp = client.get("/api/strategies")
    assert len(resp.json()) == 1

    # Get by ID
    resp = client.get(f"/api/strategies/{strategy_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == strategy_id

    # Delete
    resp = client.delete(f"/api/strategies/{strategy_id}")
    assert resp.status_code == 200

    resp = client.get("/api/strategies")
    assert len(resp.json()) == 0


def test_get_portfolio(client):
    resp = client.get("/api/portfolio")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_value" in data
    assert "cash_balance" in data


def test_list_trades_empty(client):
    resp = client.get("/api/portfolio/trades")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_bots_empty(client):
    resp = client.get("/api/bots")
    assert resp.status_code == 200
    assert resp.json() == []
