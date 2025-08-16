from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from src.config.settings import settings
from src.utils.logger import app_logger
from src.models.database import init_db
from src.api.routes import router
from src.jobs.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app_logger.info("Starting Etsy Trend Radar API...")
    
    # Initialize database
    await init_db()
    app_logger.info("Database initialized")
    
    # Start scheduler
    start_scheduler()
    app_logger.info("Scheduler started")
    
    yield
    
    # Shutdown
    app_logger.info("Shutting down Etsy Trend Radar API...")
    stop_scheduler()
    app_logger.info("Scheduler stopped")


app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    debug=settings.debug,
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "message": "Etsy Trend Radar API",
        "version": settings.api_version,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    try:
        # TODO: Add database connectivity check
        return {
            "status": "healthy",
            "version": settings.api_version,
            "database": "connected"
        }
    except Exception as e:
        app_logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )