"""Portfolio and trade history API routes."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.portfolio import PaperPortfolio, Trade, PortfolioSnapshot
from app.schemas.schemas import PortfolioResponse, TradeResponse, SnapshotResponse
from app.services.portfolio_tracker import calculate_portfolio_value

router = APIRouter()


@router.get("", response_model=PortfolioResponse)
async def get_portfolio(db: Session = Depends(get_db)):
    """Get current portfolio state with live position values."""
    portfolio = db.query(PaperPortfolio).first()
    if not portfolio:
        return PortfolioResponse(
            total_value=0, cash_balance=0, positions_value=0,
            pnl=0, pnl_pct=0, positions=[],
        )
    value_data = await calculate_portfolio_value(db, portfolio)
    return PortfolioResponse(**value_data)


@router.get("/trades", response_model=list[TradeResponse])
async def list_trades(
    limit: int = Query(50, ge=1, le=200),
    bot_id: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """List recent trades."""
    query = db.query(Trade).order_by(Trade.executed_at.desc())
    if bot_id:
        query = query.filter(Trade.bot_id == bot_id)
    trades = query.limit(limit).all()
    return trades


@router.get("/snapshots", response_model=list[SnapshotResponse])
async def list_snapshots(
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List portfolio snapshots for P&L charting."""
    portfolio = db.query(PaperPortfolio).first()
    if not portfolio:
        return []
    snapshots = (
        db.query(PortfolioSnapshot)
        .filter(PortfolioSnapshot.portfolio_id == portfolio.id)
        .order_by(PortfolioSnapshot.timestamp.asc())
        .limit(limit)
        .all()
    )
    return snapshots
