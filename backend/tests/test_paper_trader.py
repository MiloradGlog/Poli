"""Tests for the paper trading engine."""
import pytest
from app.services.paper_trader import walk_book


def test_walk_book_single_level():
    levels = [{"price": 0.10, "size": 1000}]
    avg_price, total_size = walk_book(levels, 10.0)
    assert abs(avg_price - 0.10) < 0.001
    assert abs(total_size - 100.0) < 0.1


def test_walk_book_multiple_levels():
    levels = [
        {"price": 0.10, "size": 50},   # 50 * 0.10 = $5.00
        {"price": 0.11, "size": 50},   # 50 * 0.11 = $5.50
        {"price": 0.12, "size": 100},  # 100 * 0.12 = $12.00
    ]
    # Want to spend $10
    avg_price, total_size = walk_book(levels, 10.0)
    # First level: 50 shares for $5, second level: remaining $5 / 0.11 = ~45.45 shares
    assert total_size > 90
    assert 0.10 < avg_price < 0.11


def test_walk_book_insufficient_liquidity():
    levels = [{"price": 0.10, "size": 10}]  # Only $1.00 available
    avg_price, total_size = walk_book(levels, 100.0)
    # Should fill only what's available
    assert abs(total_size - 10.0) < 0.1
    assert abs(avg_price - 0.10) < 0.001


def test_walk_book_empty():
    avg_price, total_size = walk_book([], 10.0)
    assert avg_price == 0.0
    assert total_size == 0.0
