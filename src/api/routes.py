from fastapi import APIRouter
from src.api.endpoints import keywords, trends, scraping, email, health, scheduler

router = APIRouter()

# Include all endpoint routers
router.include_router(health.router, prefix="/health", tags=["health"])
router.include_router(keywords.router, prefix="/keywords", tags=["keywords"])
router.include_router(trends.router, prefix="/trends", tags=["trends"])
router.include_router(scraping.router, prefix="/scraping", tags=["scraping"])
router.include_router(email.router, prefix="/email", tags=["email"])
router.include_router(scheduler.router, prefix="/scheduler", tags=["scheduler"])