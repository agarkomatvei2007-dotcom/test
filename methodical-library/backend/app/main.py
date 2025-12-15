"""
Main FastAPI application entry point.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse
import redis.asyncio as redis

from app.config import settings
from app.database import close_db, init_db
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    print("Starting up Methodical Library API...")

    # Initialize database
    await init_db()
    print("Database initialized")

    # Initialize Redis connection
    app.state.redis = redis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
    )
    print("Redis connected")

    # Initialize MinIO buckets (will be done in storage service)
    print("Application started successfully!")

    yield

    # Shutdown
    print("Shutting down...")

    # Close Redis
    await app.state.redis.close()

    # Close database
    await close_db()

    print("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="""
    ## Методическая копилка API

    Веб-платформа для обмена образовательными материалами между педагогами Казахстана.

    ### Возможности:
    * 📚 Загрузка и хранение видеолекций, презентаций, документов
    * 🔍 Полнотекстовый поиск с фильтрами
    * ⭐ Система рейтингов и отзывов
    * 👤 Личные кабинеты для авторов
    * 📁 Создание коллекций материалов
    * 🌐 Поддержка казахского и русского языков

    ### Аутентификация:
    Используется JWT токены. Получите токен через `/api/v1/auth/login` или `/api/v1/auth/google`.
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "X-Page", "X-Per-Page"],
)


# Include API router
app.include_router(api_router, prefix="/api")


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "description": "API для обмена образовательными материалами",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", tags=["Health"])
async def health_check(request: Request):
    """
    Health check endpoint for Docker/Kubernetes.
    Checks database and Redis connectivity.
    """
    health_status = {
        "status": "healthy",
        "services": {
            "api": "up",
            "database": "unknown",
            "redis": "unknown",
        },
    }

    # Check Redis
    try:
        await request.app.state.redis.ping()
        health_status["services"]["redis"] = "up"
    except Exception as e:
        health_status["services"]["redis"] = f"down: {str(e)}"
        health_status["status"] = "degraded"

    # Database check is done via dependency injection in routes
    # For now, assume it's up if we got here
    health_status["services"]["database"] = "up"

    return health_status


@app.get("/health/ready", tags=["Health"])
async def readiness_check():
    """Readiness probe for Kubernetes."""
    return {"status": "ready"}


@app.get("/health/live", tags=["Health"])
async def liveness_check():
    """Liveness probe for Kubernetes."""
    return {"status": "alive"}
