"""Bot management API routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.bot import Bot
from app.models.strategy import Strategy
from app.schemas.schemas import BotCreate, BotResponse, BotAction, StrategyResponse
from app.services.scheduler import start_bot, stop_bot
from app.dsl.schema import StrategyDSL

router = APIRouter()


def _bot_to_response(bot: Bot) -> BotResponse:
    """Convert a Bot ORM object to BotResponse, parsing strategy DSL."""
    strategy_resp = None
    if bot.strategy:
        dsl = StrategyDSL.model_validate_json(bot.strategy.dsl_json)
        strategy_resp = StrategyResponse(
            id=bot.strategy.id,
            name=bot.strategy.name,
            description=bot.strategy.description,
            natural_language=bot.strategy.natural_language,
            dsl=dsl,
            status=bot.strategy.status,
            created_at=bot.strategy.created_at,
            updated_at=bot.strategy.updated_at,
        )
    return BotResponse(
        id=bot.id,
        name=bot.name,
        strategy_id=bot.strategy_id,
        status=bot.status,
        interval_minutes=bot.interval_minutes,
        last_run_at=bot.last_run_at,
        error_message=bot.error_message,
        created_at=bot.created_at,
        strategy=strategy_resp,
    )


@router.post("", response_model=BotResponse)
async def create_bot(req: BotCreate, db: Session = Depends(get_db)):
    """Create a new bot."""
    strategy = db.query(Strategy).filter(Strategy.id == req.strategy_id).first()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    bot = Bot(
        name=req.name,
        strategy_id=req.strategy_id,
        interval_minutes=req.interval_minutes,
    )
    db.add(bot)
    db.commit()
    db.refresh(bot)
    return _bot_to_response(bot)


@router.get("", response_model=list[BotResponse])
async def list_bots(db: Session = Depends(get_db)):
    """List all bots."""
    bots = db.query(Bot).order_by(Bot.created_at.desc()).all()
    return [_bot_to_response(b) for b in bots]


@router.get("/{bot_id}", response_model=BotResponse)
async def get_bot(bot_id: str, db: Session = Depends(get_db)):
    """Get a bot by ID."""
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    return _bot_to_response(bot)


@router.post("/{bot_id}/action", response_model=BotResponse)
async def bot_action(bot_id: str, req: BotAction, db: Session = Depends(get_db)):
    """Start, stop, or pause a bot."""
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")

    if req.action == "start":
        bot.status = "running"
        bot.error_message = None
        db.commit()
        await start_bot(bot.id, bot.interval_minutes)
    elif req.action == "stop":
        bot.status = "stopped"
        db.commit()
        await stop_bot(bot.id)
    elif req.action == "pause":
        bot.status = "paused"
        db.commit()
        await stop_bot(bot.id)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action: {req.action}")

    db.refresh(bot)
    return _bot_to_response(bot)


@router.delete("/{bot_id}")
async def delete_bot(bot_id: str, db: Session = Depends(get_db)):
    """Delete a bot."""
    bot = db.query(Bot).filter(Bot.id == bot_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    if bot.status == "running":
        await stop_bot(bot.id)
    db.delete(bot)
    db.commit()
    return {"ok": True}
