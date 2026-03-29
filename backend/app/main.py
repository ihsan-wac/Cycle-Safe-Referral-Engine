"""FastAPI application main entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints import dashboard, fraud, referral, user
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.redis import close_redis
from app.db.session import init_db

settings = get_settings()

# Setup logging
setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_redis()


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    Cycle-Safe Referral Engine API
    
    A graph-based referral system with:
    - DAG-enforced cycle detection (<100ms)
    - Multi-level reward propagation
    - Real-time fraud detection
    - Interactive dashboard
    
    ## Key Features
    - **Cycle Detection**: Uses PostgreSQL recursive CTEs for real-time DAG validation
    - **Reward Engine**: Configurable multi-level reward distribution
    - **Fraud Protection**: Self-referral, velocity, and duplicate detection
    - **Graph Analytics**: Full ancestor/descendant traversal
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": settings.app_version}


# API v1 router
from fastapi import APIRouter

api_v1_router = APIRouter(prefix="/api/v1")

# Include endpoint routers
api_v1_router.include_router(referral.router)
api_v1_router.include_router(user.router)
api_v1_router.include_router(fraud.router)
api_v1_router.include_router(dashboard.router)

# Include v1 router in main app
app.include_router(api_v1_router)


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """Root endpoint with API info."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "api_prefix": "/api/v1",
    }
