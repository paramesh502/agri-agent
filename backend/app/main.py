from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.core.config import get_settings
from app.core.logging import setup_logging, get_logger
from app.db.database import init_db
from app.api.routes import chat, vision, farmer, weather, market

settings = get_settings()
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("starting_agri_agent", env=settings.app_env)
    await init_db()
    logger.info("database_ready")
    yield
    logger.info("shutting_down")


app = FastAPI(
    title="AgriAgent API",
    description="Agentic AI Copilot for Indian Farmers",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

app.include_router(chat.router, prefix="/api/v1")
app.include_router(vision.router, prefix="/api/v1")
app.include_router(farmer.router, prefix="/api/v1")
app.include_router(weather.router, prefix="/api/v1")
app.include_router(market.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "AgriAgent", "version": "1.0.0"}
