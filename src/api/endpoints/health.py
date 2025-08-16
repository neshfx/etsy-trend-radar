from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
from typing import Dict, Any

from src.models.database import get_db
from src.config.settings import settings
from src.utils.logger import app_logger

router = APIRouter()


@router.get("/")
async def health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Basic health check endpoint"""
    try:
        # Test database connectivity
        db.execute(text("SELECT 1"))
        db_status = "healthy"
        
    except Exception as e:
        app_logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"
        
    return {
        "status": "healthy" if db_status == "healthy" else "unhealthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.api_version,
        "database": db_status,
        "environment": "debug" if settings.debug else "production"
    }


@router.get("/detailed")
async def detailed_health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Detailed health check with system information"""
    try:
        from src.models.models import Keyword, Listing, Trend, ScrapingSession, EmailCampaign
        
        # Database connectivity
        try:
            db.execute(text("SELECT 1"))
            db_status = "healthy"
            
            # Get table counts
            keyword_count = db.query(Keyword).count()
            listing_count = db.query(Listing).count()
            trend_count = db.query(Trend).count()
            session_count = db.query(ScrapingSession).count()
            email_count = db.query(EmailCampaign).count()
            
        except Exception as e:
            app_logger.error(f"Database detailed check failed: {e}")
            db_status = "unhealthy"
            keyword_count = listing_count = trend_count = session_count = email_count = -1
            
        # Configuration status
        config_status = {
            "email_provider": settings.email_provider,
            "database_url": settings.database_url.split('://')[0] + "://***",  # Hide credentials
            "default_keywords_count": len(settings.get_keywords_list()),
            "max_pages_per_keyword": settings.max_pages_per_keyword,
            "scraping_delays": f"{settings.scraping_delay_min}-{settings.scraping_delay_max}s"
        }
        
        # Email service status
        email_configured = False
        if settings.email_provider == "beehiiv":
            email_configured = bool(settings.beehiiv_api_key and settings.beehiiv_publication_id)
        elif settings.email_provider == "mailerlite":
            email_configured = bool(settings.mailerlite_api_key)
            
        return {
            "status": "healthy" if db_status == "healthy" else "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": settings.api_version,
            "uptime": "N/A",  # Would need to track startup time
            "database": {
                "status": db_status,
                "tables": {
                    "keywords": keyword_count,
                    "listings": listing_count,
                    "trends": trend_count,
                    "scraping_sessions": session_count,
                    "email_campaigns": email_count
                }
            },
            "services": {
                "email": {
                    "provider": settings.email_provider,
                    "configured": email_configured
                },
                "scraping": {
                    "status": "available"
                }
            },
            "configuration": config_status
        }
        
    except Exception as e:
        app_logger.error(f"Detailed health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Health check failed: {str(e)}")


@router.get("/dependencies")
async def check_dependencies() -> Dict[str, Any]:
    """Check external dependencies and services"""
    results = {}
    
    # Check if Playwright is available
    try:
        from playwright.async_api import async_playwright
        results["playwright"] = {"status": "available", "version": "available"}
    except ImportError as e:
        results["playwright"] = {"status": "unavailable", "error": str(e)}
        
    # Check pandas/numpy for analysis
    try:
        import pandas as pd
        import numpy as np
        results["data_analysis"] = {
            "status": "available",
            "pandas_version": pd.__version__,
            "numpy_version": np.__version__
        }
    except ImportError as e:
        results["data_analysis"] = {"status": "unavailable", "error": str(e)}
        
    # Check email dependencies
    try:
        import aiohttp
        from jinja2 import Environment
        results["email_services"] = {
            "status": "available",
            "aiohttp": "available",
            "jinja2": "available"
        }
    except ImportError as e:
        results["email_services"] = {"status": "unavailable", "error": str(e)}
        
    # Overall status
    all_available = all(dep.get("status") == "available" for dep in results.values())
    
    return {
        "status": "all_dependencies_available" if all_available else "some_dependencies_missing",
        "timestamp": datetime.utcnow().isoformat(),
        "dependencies": results
    }