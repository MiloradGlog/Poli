"""Strategy CRUD and NL parsing API routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.strategy import Strategy
from app.schemas.schemas import (
    ParseRequest, ParseResponse, StrategyCreate, StrategyUpdate, StrategyResponse,
)
from app.services.nl_parser import parse_nl_to_dsl
from app.dsl.validator import validate_strategy
from app.dsl.schema import StrategyDSL

router = APIRouter()


@router.post("/parse", response_model=ParseResponse)
async def parse_strategy(req: ParseRequest):
    """Parse natural language into a StrategyDSL."""
    try:
        dsl = await parse_nl_to_dsl(req.natural_language)
        warnings = validate_strategy(dsl)
        return ParseResponse(dsl=dsl, warnings=warnings)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Failed to parse strategy: {e}")


@router.post("", response_model=StrategyResponse)
async def create_strategy(req: StrategyCreate, db: Session = Depends(get_db)):
    """Create a new strategy."""
    strategy = Strategy(
        name=req.name,
        description=req.description,
        natural_language=req.natural_language,
        dsl_json=req.dsl.model_dump_json(),
        status="draft",
    )
    db.add(strategy)
    db.commit()
    db.refresh(strategy)
    return _strategy_to_response(strategy)


@router.get("", response_model=list[StrategyResponse])
async def list_strategies(db: Session = Depends(get_db)):
    """List all strategies."""
    strategies = db.query(Strategy).order_by(Strategy.created_at.desc()).all()
    return [_strategy_to_response(s) for s in strategies]


@router.get("/{strategy_id}", response_model=StrategyResponse)
async def get_strategy(strategy_id: str, db: Session = Depends(get_db)):
    """Get a strategy by ID."""
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return _strategy_to_response(strategy)


@router.put("/{strategy_id}", response_model=StrategyResponse)
async def update_strategy(strategy_id: str, req: StrategyUpdate, db: Session = Depends(get_db)):
    """Update a strategy."""
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    if req.name is not None:
        strategy.name = req.name
    if req.description is not None:
        strategy.description = req.description
    if req.dsl is not None:
        strategy.dsl_json = req.dsl.model_dump_json()
    if req.status is not None:
        strategy.status = req.status

    db.commit()
    db.refresh(strategy)
    return _strategy_to_response(strategy)


@router.delete("/{strategy_id}")
async def delete_strategy(strategy_id: str, db: Session = Depends(get_db)):
    """Delete a strategy."""
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    db.delete(strategy)
    db.commit()
    return {"ok": True}


def _strategy_to_response(strategy: Strategy) -> StrategyResponse:
    """Convert a Strategy model to response, parsing dsl_json."""
    dsl = StrategyDSL.model_validate_json(strategy.dsl_json)
    return StrategyResponse(
        id=strategy.id,
        name=strategy.name,
        description=strategy.description,
        natural_language=strategy.natural_language,
        dsl=dsl,
        status=strategy.status,
        created_at=strategy.created_at,
        updated_at=strategy.updated_at,
    )
