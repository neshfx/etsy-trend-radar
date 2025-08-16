from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from src.config.settings import settings
from src.utils.logger import app_logger

# SQLAlchemy setup
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Async engine for future use
async_engine = None
AsyncSessionLocal = None

if settings.database_url.startswith("sqlite+aiosqlite"):
    async_engine = create_async_engine(settings.database_url)
    AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_db():
    if AsyncSessionLocal is None:
        raise RuntimeError("Async database not configured")
    
    async with AsyncSessionLocal() as db:
        try:
            yield db
        finally:
            await db.close()


async def init_db():
    try:
        # Import all models to ensure they are registered
        from src.models import models
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        app_logger.info("Database tables created successfully")
        
    except Exception as e:
        app_logger.error(f"Failed to initialize database: {e}")
        raise