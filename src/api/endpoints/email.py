from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from src.models.database import get_db
from src.services.email_service import EmailService
from src.core.trend_analyzer import TrendAnalyzer
from src.utils.logger import app_logger
from src.utils.exceptions import EmailServiceException

router = APIRouter()


@router.post("/send-trends")
async def send_trends_email(
    background_tasks: BackgroundTasks,
    recipient_email: Optional[str] = Query(None, description="Override recipient email"),
    top_trends_limit: int = Query(10, description="Number of top trends to include", ge=1, le=20),
    db: Session = Depends(get_db)
):
    """Send daily trends email"""
    try:
        # Get top trends
        analyzer = TrendAnalyzer(db)
        trends = analyzer.get_top_trends(limit=top_trends_limit, days=1)
        
        if not trends:
            return {
                "message": "No trends available to send",
                "status": "skipped",
                "reason": "no_trends"
            }
        
        # Send email in background
        email_service = EmailService(db)
        background_tasks.add_task(
            email_service.send_daily_trends_email,
            trends,
            recipient_email
        )
        
        return {
            "message": "Trends email scheduled for sending",
            "trends_count": len(trends),
            "recipient": recipient_email or "default",
            "status": "scheduled"
        }
        
    except EmailServiceException as e:
        app_logger.error(f"Email service error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error sending trends email: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/send-test")
async def send_test_email(
    recipient_email: str = Query(..., description="Email address to send test to"),
    db: Session = Depends(get_db)
):
    """Send a test email with sample data"""
    try:
        email_service = EmailService(db)
        result = await email_service.send_test_email(recipient_email)
        
        return {
            "message": "Test email sent",
            "recipient": recipient_email,
            "result": result
        }
        
    except EmailServiceException as e:
        app_logger.error(f"Email service error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error sending test email: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/campaigns")
async def get_email_campaigns(
    days: int = Query(30, description="Days back to look for campaigns", ge=1, le=90),
    limit: int = Query(50, description="Maximum campaigns to return", ge=1, le=100),
    status: Optional[str] = Query(None, description="Filter by status (sent, failed, pending)"),
    db: Session = Depends(get_db)
):
    """Get recent email campaigns"""
    try:
        from src.models.models import EmailCampaign
        from sqlalchemy import desc
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        query = db.query(EmailCampaign).filter(
            EmailCampaign.created_at >= cutoff_date
        )
        
        if status:
            if status not in ["sent", "failed", "pending"]:
                raise HTTPException(status_code=400, detail="Invalid status. Must be: sent, failed, or pending")
            query = query.filter(EmailCampaign.status == status)
            
        campaigns = query.order_by(desc(EmailCampaign.created_at)).limit(limit).all()
        
        # Calculate summary statistics
        total_campaigns = len(campaigns)
        sent_campaigns = len([c for c in campaigns if c.status == "sent"])
        failed_campaigns = len([c for c in campaigns if c.status == "failed"])
        pending_campaigns = len([c for c in campaigns if c.status == "pending"])
        
        return {
            "period_days": days,
            "summary": {
                "total_campaigns": total_campaigns,
                "sent": sent_campaigns,
                "failed": failed_campaigns,
                "pending": pending_campaigns,
                "success_rate": round((sent_campaigns / total_campaigns) * 100, 1) if total_campaigns > 0 else 0
            },
            "campaigns": [
                {
                    "campaign_id": campaign.campaign_id,
                    "subject": campaign.subject,
                    "recipient_email": campaign.recipient_email,
                    "provider": campaign.provider,
                    "status": campaign.status,
                    "trends_count": len(campaign.trends_included or []),
                    "created_at": campaign.created_at.isoformat(),
                    "sent_at": campaign.sent_at.isoformat() if campaign.sent_at else None,
                    "error_message": campaign.error_message
                }
                for campaign in campaigns
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error getting email campaigns: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/campaigns/{campaign_id}")
async def get_email_campaign(
    campaign_id: str,
    db: Session = Depends(get_db)
):
    """Get details of a specific email campaign"""
    try:
        from src.models.models import EmailCampaign, Trend, Keyword
        
        campaign = db.query(EmailCampaign).filter(
            EmailCampaign.campaign_id == campaign_id
        ).first()
        
        if not campaign:
            raise HTTPException(status_code=404, detail="Email campaign not found")
            
        # Get associated trends if available
        trends_data = []
        if campaign.trends_included:
            trends = db.query(Trend).join(Keyword).filter(
                Trend.id.in_(campaign.trends_included)
            ).all()
            
            trends_data = [
                {
                    "id": trend.id,
                    "keyword": trend.keyword_obj.keyword,
                    "trend_score": trend.trend_score,
                    "date_calculated": trend.date_calculated.isoformat()
                }
                for trend in trends
            ]
            
        return {
            "campaign": {
                "campaign_id": campaign.campaign_id,
                "subject": campaign.subject,
                "recipient_email": campaign.recipient_email,
                "provider": campaign.provider,
                "status": campaign.status,
                "created_at": campaign.created_at.isoformat(),
                "sent_at": campaign.sent_at.isoformat() if campaign.sent_at else None,
                "error_message": campaign.error_message,
                "provider_response": campaign.provider_response,
                "template_data": campaign.template_data
            },
            "trends_included": trends_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error getting email campaign: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/templates/preview")
async def preview_email_template(
    template_name: str = Query("daily_trends", description="Template to preview"),
    db: Session = Depends(get_db)
):
    """Preview an email template with sample data"""
    try:
        if template_name != "daily_trends":
            raise HTTPException(status_code=400, detail="Invalid template name")
            
        # Get some sample trends for preview
        analyzer = TrendAnalyzer(db)
        trends = analyzer.get_top_trends(limit=5, days=7)
        
        if not trends:
            # Create mock trends if no real data available
            from src.models.models import Keyword, TrendResponse
            
            mock_keyword = Keyword(id=1, keyword="sample keyword")
            trends = [
                TrendResponse(
                    id=1,
                    keyword_id=1,
                    keyword_obj=mock_keyword,
                    trend_score=85.5,
                    confidence_score=78.2,
                    velocity_score=82.1,
                    popularity_score=89.3,
                    price_trend="up",
                    average_price=45.99,
                    total_listings=156,
                    total_sales=423,
                    growth_rate=25.8,
                    analysis_period_days=7,
                    date_calculated=datetime.utcnow()
                )
            ]
        
        # Generate preview
        email_service = EmailService(db)
        email_data = email_service._prepare_email_data(trends)
        subject = f"🔥 Etsy Emerging Trends - {email_data['date_formatted']}"
        
        template = email_service.templates.get_template('daily_trends')
        html_content = template.render(
            subject=subject,
            trends=trends,
            **email_data
        )
        
        return {
            "template_name": template_name,
            "subject": subject,
            "html_content": html_content,
            "trends_count": len(trends),
            "generated_at": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error previewing email template: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/config")
async def get_email_configuration():
    """Get current email service configuration (without sensitive data)"""
    try:
        from src.config.settings import settings
        
        config = {
            "email_provider": settings.email_provider,
            "from_email": settings.from_email,
            "to_email": settings.to_email,
            "provider_configured": False
        }
        
        # Check if provider is configured (without exposing keys)
        if settings.email_provider == "beehiiv":
            config["provider_configured"] = bool(
                settings.beehiiv_api_key and settings.beehiiv_publication_id
            )
            config["beehiiv_publication_id"] = settings.beehiiv_publication_id
        elif settings.email_provider == "mailerlite":
            config["provider_configured"] = bool(settings.mailerlite_api_key)
            config["mailerlite_group_id"] = settings.mailerlite_group_id
            
        return config
        
    except Exception as e:
        app_logger.error(f"Error getting email configuration: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/statistics")
async def get_email_statistics(
    days: int = Query(30, description="Days to analyze", ge=1, le=90),
    db: Session = Depends(get_db)
):
    """Get email campaign statistics"""
    try:
        from src.models.models import EmailCampaign
        from sqlalchemy import func
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Overall statistics
        overall_stats = db.query(
            func.count(EmailCampaign.id).label('total_campaigns'),
            func.sum(
                func.case([(EmailCampaign.status == 'sent', 1)], else_=0)
            ).label('sent_campaigns'),
            func.sum(
                func.case([(EmailCampaign.status == 'failed', 1)], else_=0)
            ).label('failed_campaigns'),
            func.sum(
                func.case([(EmailCampaign.status == 'pending', 1)], else_=0)
            ).label('pending_campaigns')
        ).filter(EmailCampaign.created_at >= cutoff_date).first()
        
        # Provider statistics
        provider_stats = db.query(
            EmailCampaign.provider,
            func.count(EmailCampaign.id).label('count'),
            func.sum(
                func.case([(EmailCampaign.status == 'sent', 1)], else_=0)
            ).label('successful')
        ).filter(
            EmailCampaign.created_at >= cutoff_date
        ).group_by(EmailCampaign.provider).all()
        
        # Daily email activity
        daily_activity = db.query(
            func.date(EmailCampaign.created_at).label('date'),
            func.count(EmailCampaign.id).label('campaigns_created'),
            func.sum(
                func.case([(EmailCampaign.status == 'sent', 1)], else_=0)
            ).label('campaigns_sent')
        ).filter(
            EmailCampaign.created_at >= cutoff_date
        ).group_by(func.date(EmailCampaign.created_at)).order_by(
            func.date(EmailCampaign.created_at)
        ).all()
        
        total_campaigns = overall_stats.total_campaigns or 0
        sent_campaigns = overall_stats.sent_campaigns or 0
        
        return {
            "analysis_period_days": days,
            "summary": {
                "total_campaigns": total_campaigns,
                "sent_campaigns": sent_campaigns,
                "failed_campaigns": overall_stats.failed_campaigns or 0,
                "pending_campaigns": overall_stats.pending_campaigns or 0,
                "success_rate": round((sent_campaigns / total_campaigns) * 100, 1) if total_campaigns > 0 else 0
            },
            "provider_performance": [
                {
                    "provider": stat.provider,
                    "total_campaigns": stat.count,
                    "successful_campaigns": stat.successful,
                    "success_rate": round((stat.successful / stat.count) * 100, 1) if stat.count > 0 else 0
                }
                for stat in provider_stats
            ],
            "daily_activity": [
                {
                    "date": activity.date.isoformat(),
                    "campaigns_created": activity.campaigns_created,
                    "campaigns_sent": activity.campaigns_sent
                }
                for activity in daily_activity
            ]
        }
        
    except Exception as e:
        app_logger.error(f"Error getting email statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")