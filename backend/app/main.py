import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import engine, Base
from app.api import markets, strategies, bots, portfolio

settings = get_settings()
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")

    # Initialize portfolio if needed
    from app.database import SessionLocal
    from app.models.portfolio import PaperPortfolio
    db = SessionLocal()
    try:
        portfolio_obj = db.query(PaperPortfolio).first()
        if not portfolio_obj:
            portfolio_obj = PaperPortfolio(cash_balance=settings.initial_balance)
            db.add(portfolio_obj)
            db.commit()
            logger.info(f"Created paper portfolio with ${settings.initial_balance} balance")
    finally:
        db.close()

    # Start scheduler
    from app.services.scheduler import start_scheduler
    await start_scheduler()
    logger.info("Bot scheduler started")

    yield

    # Shutdown
    from app.services.scheduler import shutdown_scheduler
    await shutdown_scheduler()
    logger.info("Bot scheduler stopped")


app = FastAPI(title="Poli", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(markets.router, prefix="/api/markets", tags=["markets"])
app.include_router(strategies.router, prefix="/api/strategies", tags=["strategies"])
app.include_router(bots.router, prefix="/api/bots", tags=["bots"])
app.include_router(portfolio.router, prefix="/api/portfolio", tags=["portfolio"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}
