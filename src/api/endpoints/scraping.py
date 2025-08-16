from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from src.models.database import get_db
from src.services.scraper import ScrapingService
from src.utils.logger import app_logger
from src.utils.exceptions import ScrapingException

router = APIRouter()


@router.post("/trigger")
async def trigger_scraping(
    background_tasks: BackgroundTasks,
    keyword_ids: Optional[List[int]] = Query(None, description="Specific keyword IDs to scrape"),
    db: Session = Depends(get_db)
):
    """Manually trigger scraping for keywords"""
    try:
        scraping_service = ScrapingService(db)
        
        # Run scraping in background
        background_tasks.add_task(
            scraping_service.scrape_keywords, 
            keyword_ids
        )
        
        return {
            "message": "Scraping job started in background",
            "keyword_ids": keyword_ids,
            "status": "started"
        }
        
    except ScrapingException as e:
        app_logger.error(f"Scraping error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error triggering scraping: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/status")
async def get_scraping_status(
    days: int = Query(7, description="Days back to look for sessions", ge=1, le=30),
    limit: int = Query(20, description="Maximum sessions to return", ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get status of recent scraping sessions"""
    try:
        from src.models.models import ScrapingSession, Keyword
        from sqlalchemy import desc
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        sessions = db.query(ScrapingSession).join(Keyword).filter(
            ScrapingSession.started_at >= cutoff_date
        ).order_by(desc(ScrapingSession.started_at)).limit(limit).all()
        
        # Calculate summary statistics
        total_sessions = len(sessions)
        completed_sessions = len([s for s in sessions if s.status == "completed"])
        failed_sessions = len([s for s in sessions if s.status == "failed"])
        running_sessions = len([s for s in sessions if s.status == "running"])
        
        total_listings = sum(s.listings_found for s in sessions if s.listings_found)
        
        return {
            "period_days": days,
            "summary": {
                "total_sessions": total_sessions,
                "completed": completed_sessions,
                "failed": failed_sessions,
                "running": running_sessions,
                "total_listings_scraped": total_listings,
                "success_rate": round((completed_sessions / total_sessions) * 100, 1) if total_sessions > 0 else 0
            },
            "recent_sessions": [
                {
                    "session_id": session.session_id,
                    "keyword": session.keyword_obj.keyword,
                    "status": session.status,
                    "pages_scraped": session.pages_scraped,
                    "listings_found": session.listings_found,
                    "started_at": session.started_at.isoformat(),
                    "completed_at": session.completed_at.isoformat() if session.completed_at else None,
                    "duration_minutes": (
                        (session.completed_at - session.started_at).total_seconds() / 60 
                        if session.completed_at else None
                    ),
                    "error_message": session.error_message
                }
                for session in sessions
            ]
        }
        
    except Exception as e:
        app_logger.error(f"Error getting scraping status: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/sessions/{session_id}")
async def get_scraping_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Get details of a specific scraping session"""
    try:
        from src.models.models import ScrapingSession, Listing
        
        session = db.query(ScrapingSession).filter(
            ScrapingSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Scraping session not found")
            
        # Get associated listings
        listings = db.query(Listing).filter(
            Listing.scraping_session_id == session.id
        ).order_by(Listing.listing_rank).all()
        
        return {
            "session": {
                "session_id": session.session_id,
                "keyword": session.keyword_obj.keyword,
                "keyword_id": session.keyword_id,
                "status": session.status,
                "pages_scraped": session.pages_scraped,
                "listings_found": session.listings_found,
                "started_at": session.started_at.isoformat(),
                "completed_at": session.completed_at.isoformat() if session.completed_at else None,
                "error_message": session.error_message
            },
            "listings": [
                {
                    "id": listing.id,
                    "title": listing.title,
                    "price": listing.price,
                    "url": listing.url,
                    "shop_name": listing.shop_name,
                    "sales_count": listing.sales_count,
                    "listing_rank": listing.listing_rank,
                    "is_promoted": listing.is_promoted,
                    "date_scraped": listing.date_scraped.isoformat()
                }
                for listing in listings
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error getting scraping session: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/listings")
async def get_recent_listings(
    keyword_id: Optional[int] = Query(None, description="Filter by keyword ID"),
    days: int = Query(7, description="Days back to look", ge=1, le=30),
    limit: int = Query(50, description="Maximum listings to return", ge=1, le=200),
    db: Session = Depends(get_db)
):
    """Get recent scraped listings"""
    try:
        from src.models.models import Listing, Keyword
        from sqlalchemy import desc
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        query = db.query(Listing).join(Keyword).filter(
            Listing.date_scraped >= cutoff_date
        )
        
        if keyword_id:
            query = query.filter(Listing.keyword_id == keyword_id)
            
        listings = query.order_by(desc(Listing.date_scraped)).limit(limit).all()
        
        return {
            "period_days": days,
            "keyword_id": keyword_id,
            "total_listings": len(listings),
            "listings": [
                {
                    "id": listing.id,
                    "title": listing.title,
                    "price": listing.price,
                    "url": listing.url,
                    "shop_name": listing.shop_name,
                    "sales_count": listing.sales_count,
                    "keyword": listing.keyword_obj.keyword,
                    "listing_rank": listing.listing_rank,
                    "is_promoted": listing.is_promoted,
                    "date_scraped": listing.date_scraped.isoformat()
                }
                for listing in listings
            ]
        }
        
    except Exception as e:
        app_logger.error(f"Error getting recent listings: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/statistics")
async def get_scraping_statistics(
    days: int = Query(30, description="Days to analyze", ge=1, le=90),
    db: Session = Depends(get_db)
):
    """Get comprehensive scraping statistics"""
    try:
        from src.models.models import Listing, ScrapingSession, Keyword
        from sqlalchemy import func
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Listing statistics
        listing_stats = db.query(
            func.count(Listing.id).label('total_listings'),
            func.count(func.distinct(Listing.keyword_id)).label('keywords_scraped'),
            func.count(func.distinct(Listing.shop_name)).label('unique_shops'),
            func.avg(Listing.price).label('avg_price'),
            func.sum(Listing.sales_count).label('total_sales')
        ).filter(
            Listing.date_scraped >= cutoff_date
        ).first()
        
        # Session statistics
        session_stats = db.query(
            func.count(ScrapingSession.id).label('total_sessions'),
            func.sum(ScrapingSession.pages_scraped).label('total_pages'),
            func.avg(
                func.extract('epoch', ScrapingSession.completed_at - ScrapingSession.started_at) / 60
            ).label('avg_duration_minutes')
        ).filter(
            ScrapingSession.started_at >= cutoff_date,
            ScrapingSession.status == 'completed'
        ).first()
        
        # Success rate by keyword
        keyword_success = db.query(
            Keyword.keyword,
            func.count(ScrapingSession.id).label('total_attempts'),
            func.sum(
                func.case([(ScrapingSession.status == 'completed', 1)], else_=0)
            ).label('successful_attempts')
        ).join(ScrapingSession).filter(
            ScrapingSession.started_at >= cutoff_date
        ).group_by(Keyword.keyword).all()
        
        # Daily scraping activity
        daily_activity = db.query(
            func.date(Listing.date_scraped).label('date'),
            func.count(Listing.id).label('listings_count'),
            func.count(func.distinct(Listing.keyword_id)).label('keywords_count')
        ).filter(
            Listing.date_scraped >= cutoff_date
        ).group_by(func.date(Listing.date_scraped)).order_by(
            func.date(Listing.date_scraped)
        ).all()
        
        return {
            "analysis_period_days": days,
            "listing_statistics": {
                "total_listings": listing_stats.total_listings or 0,
                "keywords_scraped": listing_stats.keywords_scraped or 0,
                "unique_shops": listing_stats.unique_shops or 0,
                "average_price": round(float(listing_stats.avg_price), 2) if listing_stats.avg_price else None,
                "total_sales": int(listing_stats.total_sales) if listing_stats.total_sales else 0
            },
            "session_statistics": {
                "total_sessions": session_stats.total_sessions or 0,
                "total_pages_scraped": session_stats.total_pages or 0,
                "average_duration_minutes": round(float(session_stats.avg_duration_minutes), 1) if session_stats.avg_duration_minutes else None
            },
            "keyword_performance": [
                {
                    "keyword": kw.keyword,
                    "total_attempts": kw.total_attempts,
                    "successful_attempts": kw.successful_attempts,
                    "success_rate": round((kw.successful_attempts / kw.total_attempts) * 100, 1) if kw.total_attempts > 0 else 0
                }
                for kw in keyword_success
            ],
            "daily_activity": [
                {
                    "date": activity.date.isoformat(),
                    "listings_scraped": activity.listings_count,
                    "keywords_active": activity.keywords_count
                }
                for activity in daily_activity
            ]
        }
        
    except Exception as e:
        app_logger.error(f"Error getting scraping statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/sessions/{session_id}")
async def delete_scraping_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Delete a scraping session and associated listings"""
    try:
        from src.models.models import ScrapingSession, Listing
        
        session = db.query(ScrapingSession).filter(
            ScrapingSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Scraping session not found")
            
        # Delete associated listings
        listings_deleted = db.query(Listing).filter(
            Listing.scraping_session_id == session.id
        ).delete()
        
        # Delete session
        db.delete(session)
        db.commit()
        
        return {
            "message": "Scraping session deleted successfully",
            "session_id": session_id,
            "listings_deleted": listings_deleted
        }
        
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error deleting scraping session: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail="Internal server error")