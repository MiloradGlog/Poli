"""Bot scheduler — runs strategy evaluations on intervals using APScheduler."""
import json
import logging
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.bot import Bot
from app.models.portfolio import PaperPortfolio
from app.dsl.schema import StrategyDSL
from app.services.strategy_engine import evaluate_strategy
from app.services.portfolio_tracker import take_snapshot

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def bot_tick(bot_id: str):
    """Execute a single bot evaluation cycle."""
    db = SessionLocal()
    try:
        bot = db.query(Bot).filter(Bot.id == bot_id).first()
        if not bot or bot.status != "running":
            return

        portfolio = db.query(PaperPortfolio).first()
        if not portfolio:
            logger.error("No portfolio found")
            return

        try:
            dsl = StrategyDSL.model_validate_json(bot.strategy.dsl_json)
        except Exception as e:
            bot.status = "error"
            bot.error_message = f"Invalid strategy DSL: {e}"
            db.commit()
            return

        try:
            results = await evaluate_strategy(db, portfolio, dsl, bot_id=bot.id)
            bot.last_run_at = datetime.now(timezone.utc)
            bot.error_message = None
            db.commit()

            if results:
                logger.info(f"Bot {bot.name} tick: {len(results)} actions")
                await take_snapshot(db, portfolio)

        except Exception as e:
            logger.error(f"Bot {bot.id} tick error: {e}")
            bot.error_message = str(e)
            db.commit()

    finally:
        db.close()


async def start_bot(bot_id: str, interval_minutes: int = 5):
    """Schedule a bot to run on an interval."""
    job_id = f"bot_{bot_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)

    scheduler.add_job(
        bot_tick,
        trigger=IntervalTrigger(minutes=interval_minutes),
        id=job_id,
        args=[bot_id],
        replace_existing=True,
    )
    # Run immediately on start
    await bot_tick(bot_id)
    logger.info(f"Bot {bot_id} scheduled every {interval_minutes}m")


async def stop_bot(bot_id: str):
    """Remove a bot's scheduled job."""
    job_id = f"bot_{bot_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
    logger.info(f"Bot {bot_id} unscheduled")


async def start_scheduler():
    """Start the APScheduler."""
    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started")

    # Resume running bots
    db = SessionLocal()
    try:
        running_bots = db.query(Bot).filter(Bot.status == "running").all()
        for bot in running_bots:
            await start_bot(bot.id, bot.interval_minutes)
            logger.info(f"Resumed bot {bot.name}")
    finally:
        db.close()


async def shutdown_scheduler():
    """Shut down the scheduler gracefully."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
