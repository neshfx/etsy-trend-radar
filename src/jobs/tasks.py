import asyncio
from datetime import datetime
from typing import Dict, Any

from src.config.settings import settings
from src.utils.logger import app_logger
from src.models.database import SessionLocal
from src.services.scraper import ScrapingService
from src.services.email_service import EmailService
from src.core.trend_analyzer import TrendAnalyzer
from src.core.keyword_manager import KeywordManager


async def scheduled_scraping_task() -> Dict[str, Any]:
    """
    Scheduled task to scrape Etsy for all active keywords
    Runs daily at the configured time
    """
    task_start = datetime.utcnow()
    app_logger.info("Starting scheduled scraping task")
    
    db = SessionLocal()
    result = {
        "task": "scraping",
        "started_at": task_start.isoformat(),
        "status": "started",
        "keywords_scraped": 0,
        "total_listings": 0,
        "errors": []
    }
    
    try:
        # Initialize default keywords if none exist
        keyword_manager = KeywordManager(db)
        keywords = keyword_manager.get_keywords(active_only=True)
        
        if not keywords:
            app_logger.info("No active keywords found, initializing defaults")
            keywords = keyword_manager.initialize_default_keywords()
            
        if not keywords:
            result["status"] = "skipped"
            result["reason"] = "no_keywords"
            app_logger.warning("No keywords available for scraping")
            return result
            
        # Perform scraping
        scraping_service = ScrapingService(db)
        scraping_result = await scraping_service.scrape_keywords()
        
        result.update({
            "status": "completed",
            "keywords_scraped": scraping_result.get("keywords_scraped", 0),
            "total_listings": scraping_result.get("total_listings", 0),
            "session_id": scraping_result.get("session_id"),
            "errors": scraping_result.get("errors", [])
        })
        
        task_duration = (datetime.utcnow() - task_start).total_seconds()
        result["duration_seconds"] = task_duration
        
        app_logger.info(
            f"Scheduled scraping completed: {result['keywords_scraped']} keywords, "
            f"{result['total_listings']} listings in {task_duration:.1f}s"
        )
        
    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
        app_logger.error(f"Scheduled scraping task failed: {e}")
        
    finally:
        db.close()
        result["completed_at"] = datetime.utcnow().isoformat()
        
    return result


async def scheduled_analysis_task() -> Dict[str, Any]:
    """
    Scheduled task to analyze trends for all active keywords
    Runs daily after scraping
    """
    task_start = datetime.utcnow()
    app_logger.info("Starting scheduled trend analysis task")
    
    db = SessionLocal()
    result = {
        "task": "analysis",
        "started_at": task_start.isoformat(),
        "status": "started",
        "trends_analyzed": 0,
        "top_trend_score": 0.0
    }
    
    try:
        # Perform trend analysis
        analyzer = TrendAnalyzer(db)
        trends = analyzer.analyze_trends(
            analysis_period_days=7,  # Analyze last 7 days
            min_listings=5  # Require at least 5 listings
        )
        
        result.update({
            "status": "completed",
            "trends_analyzed": len(trends),
            "top_trend_score": max((t.trend_score for t in trends), default=0.0)
        })
        
        if trends:
            # Add summary of top trends
            top_5_trends = trends[:5]
            result["top_trends"] = [
                {
                    "keyword": trend.keyword_obj.keyword,
                    "trend_score": trend.trend_score,
                    "confidence_score": trend.confidence_score
                }
                for trend in top_5_trends
            ]
            
        task_duration = (datetime.utcnow() - task_start).total_seconds()
        result["duration_seconds"] = task_duration
        
        app_logger.info(
            f"Scheduled analysis completed: {result['trends_analyzed']} trends analyzed "
            f"in {task_duration:.1f}s"
        )
        
    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
        app_logger.error(f"Scheduled analysis task failed: {e}")
        
    finally:
        db.close()
        result["completed_at"] = datetime.utcnow().isoformat()
        
    return result


async def scheduled_email_task() -> Dict[str, Any]:
    """
    Scheduled task to send daily trends email
    Runs daily after analysis
    """
    task_start = datetime.utcnow()
    app_logger.info("Starting scheduled email task")
    
    db = SessionLocal()
    result = {
        "task": "email",
        "started_at": task_start.isoformat(),
        "status": "started",
        "email_sent": False
    }
    
    try:
        # Get top trends from recent analysis
        analyzer = TrendAnalyzer(db)
        trends = analyzer.get_top_trends(limit=10, days=1)
        
        if not trends:
            # Try getting trends from last 3 days if no recent trends
            trends = analyzer.get_top_trends(limit=10, days=3)
            
        if not trends:
            result.update({
                "status": "skipped",
                "reason": "no_trends",
                "message": "No trends available to send"
            })
            app_logger.warning("No trends available for email newsletter")
            return result
            
        # Send email
        email_service = EmailService(db)
        email_result = await email_service.send_daily_trends_email(trends)
        
        result.update({
            "status": "completed" if email_result.get("status") == "sent" else "failed",
            "email_sent": email_result.get("status") == "sent",
            "trends_count": email_result.get("trends_count", 0),
            "recipient": email_result.get("recipient"),
            "campaign_id": email_result.get("campaign_id")
        })
        
        if email_result.get("provider_result", {}).get("error"):
            result["error"] = email_result["provider_result"]["error"]
            
        task_duration = (datetime.utcnow() - task_start).total_seconds()
        result["duration_seconds"] = task_duration
        
        if result["email_sent"]:
            app_logger.info(
                f"Scheduled email sent successfully: {result['trends_count']} trends "
                f"to {result['recipient']} in {task_duration:.1f}s"
            )
        else:
            app_logger.error(f"Scheduled email failed: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
        app_logger.error(f"Scheduled email task failed: {e}")
        
    finally:
        db.close()
        result["completed_at"] = datetime.utcnow().isoformat()
        
    return result


async def manual_full_pipeline_task() -> Dict[str, Any]:
    """
    Run the complete pipeline manually: scraping -> analysis -> email
    Useful for testing or manual execution
    """
    pipeline_start = datetime.utcnow()
    app_logger.info("Starting manual full pipeline task")
    
    result = {
        "task": "full_pipeline",
        "started_at": pipeline_start.isoformat(),
        "status": "started",
        "steps_completed": [],
        "steps_failed": []
    }
    
    try:
        # Step 1: Scraping
        app_logger.info("Pipeline step 1/3: Scraping")
        scraping_result = await scheduled_scraping_task()
        
        if scraping_result["status"] == "completed":
            result["steps_completed"].append("scraping")
            result["scraping_result"] = scraping_result
            
            # Wait a bit between steps
            await asyncio.sleep(5)
            
            # Step 2: Analysis
            app_logger.info("Pipeline step 2/3: Analysis")
            analysis_result = await scheduled_analysis_task()
            
            if analysis_result["status"] == "completed":
                result["steps_completed"].append("analysis")
                result["analysis_result"] = analysis_result
                
                # Wait a bit between steps
                await asyncio.sleep(5)
                
                # Step 3: Email
                app_logger.info("Pipeline step 3/3: Email")
                email_result = await scheduled_email_task()
                
                if email_result["status"] == "completed":
                    result["steps_completed"].append("email")
                    result["email_result"] = email_result
                else:
                    result["steps_failed"].append("email")
                    
            else:
                result["steps_failed"].append("analysis")
                
        else:
            result["steps_failed"].append("scraping")
            
        # Determine overall status
        if len(result["steps_failed"]) == 0:
            result["status"] = "completed"
        elif len(result["steps_completed"]) > 0:
            result["status"] = "partially_completed"
        else:
            result["status"] = "failed"
            
        pipeline_duration = (datetime.utcnow() - pipeline_start).total_seconds()
        result["duration_seconds"] = pipeline_duration
        
        app_logger.info(
            f"Manual pipeline completed: {len(result['steps_completed'])}/3 steps successful "
            f"in {pipeline_duration:.1f}s"
        )
        
    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
        app_logger.error(f"Manual pipeline task failed: {e}")
        
    finally:
        result["completed_at"] = datetime.utcnow().isoformat()
        
    return result


async def cleanup_old_data_task(days_to_keep: int = 30) -> Dict[str, Any]:
    """
    Cleanup old data to maintain database size
    Remove old listings, trends, scraping sessions, and email campaigns
    """
    task_start = datetime.utcnow()
    app_logger.info(f"Starting cleanup task for data older than {days_to_keep} days")
    
    db = SessionLocal()
    result = {
        "task": "cleanup",
        "started_at": task_start.isoformat(),
        "status": "started",
        "days_to_keep": days_to_keep,
        "records_deleted": {}
    }
    
    try:
        from src.models.models import Listing, Trend, ScrapingSession, EmailCampaign
        from datetime import timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
        
        # Clean up old listings
        old_listings = db.query(Listing).filter(Listing.date_scraped < cutoff_date)
        listings_count = old_listings.count()
        old_listings.delete()
        result["records_deleted"]["listings"] = listings_count
        
        # Clean up old trends (keep some for historical analysis)
        old_trends = db.query(Trend).filter(Trend.date_calculated < cutoff_date)
        trends_count = old_trends.count()
        old_trends.delete()
        result["records_deleted"]["trends"] = trends_count
        
        # Clean up old scraping sessions
        old_sessions = db.query(ScrapingSession).filter(ScrapingSession.started_at < cutoff_date)
        sessions_count = old_sessions.count()
        old_sessions.delete()
        result["records_deleted"]["scraping_sessions"] = sessions_count
        
        # Clean up old email campaigns
        old_campaigns = db.query(EmailCampaign).filter(EmailCampaign.created_at < cutoff_date)
        campaigns_count = old_campaigns.count()
        old_campaigns.delete()
        result["records_deleted"]["email_campaigns"] = campaigns_count
        
        db.commit()
        
        total_deleted = sum(result["records_deleted"].values())
        result["status"] = "completed"
        result["total_records_deleted"] = total_deleted
        
        task_duration = (datetime.utcnow() - task_start).total_seconds()
        result["duration_seconds"] = task_duration
        
        app_logger.info(
            f"Cleanup completed: {total_deleted} records deleted in {task_duration:.1f}s"
        )
        
    except Exception as e:
        db.rollback()
        result["status"] = "failed"
        result["error"] = str(e)
        app_logger.error(f"Cleanup task failed: {e}")
        
    finally:
        db.close()
        result["completed_at"] = datetime.utcnow().isoformat()
        
    return result