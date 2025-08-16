from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any

from src.models.database import get_db
from src.models.models import TrendResponse
from src.core.trend_analyzer import TrendAnalyzer
from src.utils.logger import app_logger
from src.utils.exceptions import TrendAnalysisException

router = APIRouter()


@router.get("/", response_model=List[TrendResponse])
async def get_top_trends(
    limit: int = Query(10, description="Number of top trends to return", ge=1, le=50),
    days: int = Query(1, description="Days back to look for trends", ge=1, le=30),
    db: Session = Depends(get_db)
):
    """Get top trending keywords"""
    try:
        analyzer = TrendAnalyzer(db)
        trends = analyzer.get_top_trends(limit=limit, days=days)
        return trends
    except TrendAnalysisException as e:
        app_logger.error(f"Trend analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error getting trends: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/analyze")
async def analyze_trends(
    analysis_period_days: int = Query(7, description="Number of days to analyze", ge=1, le=30),
    min_listings: int = Query(5, description="Minimum listings required for analysis", ge=1),
    db: Session = Depends(get_db)
):
    """Trigger trend analysis for all active keywords"""
    try:
        analyzer = TrendAnalyzer(db)
        trends = analyzer.analyze_trends(
            analysis_period_days=analysis_period_days,
            min_listings=min_listings
        )
        
        return {
            "message": "Trend analysis completed",
            "trends_analyzed": len(trends),
            "analysis_period_days": analysis_period_days,
            "min_listings_required": min_listings,
            "top_trends": trends[:5]  # Return top 5 for summary
        }
    except TrendAnalysisException as e:
        app_logger.error(f"Trend analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error analyzing trends: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/keyword/{keyword_id}")
async def get_keyword_trends(
    keyword_id: int,
    days: int = Query(30, description="Number of days of trend history", ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Get trend history for a specific keyword"""
    try:
        analyzer = TrendAnalyzer(db)
        trend_history = analyzer.get_trend_history(keyword_id, days)
        
        return {
            "keyword_id": keyword_id,
            "period_days": days,
            "trend_count": len(trend_history),
            "trends": trend_history
        }
    except TrendAnalysisException as e:
        app_logger.error(f"Trend analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        app_logger.error(f"Unexpected error getting keyword trends: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/summary")
async def get_trends_summary(
    days: int = Query(7, description="Days to summarize", ge=1, le=30),
    db: Session = Depends(get_db)
):
    """Get a summary of trending activity"""
    try:
        from src.models.models import Trend, Keyword
        from sqlalchemy import func, desc
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Get trend statistics
        trend_stats = db.query(
            func.count(Trend.id).label('total_trends'),
            func.avg(Trend.trend_score).label('avg_score'),
            func.max(Trend.trend_score).label('max_score'),
            func.count(func.distinct(Trend.keyword_id)).label('keywords_analyzed')
        ).filter(Trend.date_calculated >= cutoff_date).first()
        
        # Get top performers
        top_trends = db.query(Trend).join(Keyword).filter(
            Trend.date_calculated >= cutoff_date,
            Keyword.is_active == True
        ).order_by(desc(Trend.trend_score)).limit(5).all()
        
        # Get price trend distribution
        price_trends = db.query(
            Trend.price_trend,
            func.count(Trend.id).label('count')
        ).filter(
            Trend.date_calculated >= cutoff_date,
            Trend.price_trend.isnot(None)
        ).group_by(Trend.price_trend).all()
        
        return {
            "period_days": days,
            "summary_statistics": {
                "total_trend_analyses": trend_stats.total_trends or 0,
                "average_trend_score": round(float(trend_stats.avg_score), 2) if trend_stats.avg_score else 0,
                "highest_trend_score": round(float(trend_stats.max_score), 2) if trend_stats.max_score else 0,
                "keywords_analyzed": trend_stats.keywords_analyzed or 0
            },
            "top_performers": [
                {
                    "keyword": trend.keyword_obj.keyword,
                    "trend_score": trend.trend_score,
                    "growth_rate": trend.growth_rate,
                    "total_listings": trend.total_listings
                }
                for trend in top_trends
            ],
            "price_trend_distribution": {
                trend.price_trend: trend.count
                for trend in price_trends
            }
        }
        
    except Exception as e:
        app_logger.error(f"Error getting trends summary: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/leaderboard")
async def get_trends_leaderboard(
    days: int = Query(7, description="Days to look back", ge=1, le=30),
    metric: str = Query("trend_score", description="Metric to rank by"),
    limit: int = Query(20, description="Number of results", ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get a leaderboard of trends by various metrics"""
    try:
        from src.models.models import Trend, Keyword
        from sqlalchemy import desc, asc
        from datetime import datetime, timedelta
        
        # Validate metric
        valid_metrics = [
            "trend_score", "velocity_score", "popularity_score", 
            "growth_rate", "total_listings", "total_sales", "confidence_score"
        ]
        
        if metric not in valid_metrics:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid metric. Must be one of: {valid_metrics}"
            )
            
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Get latest trend for each keyword
        subquery = db.query(
            Trend.keyword_id,
            func.max(Trend.date_calculated).label('latest_date')
        ).filter(
            Trend.date_calculated >= cutoff_date
        ).group_by(Trend.keyword_id).subquery()
        
        # Order by the selected metric
        order_column = getattr(Trend, metric)
        order_by = desc(order_column) if metric != "confidence_score" else desc(order_column)
        
        trends = db.query(Trend).join(
            subquery,
            (Trend.keyword_id == subquery.c.keyword_id) &
            (Trend.date_calculated == subquery.c.latest_date)
        ).join(Keyword).filter(
            Keyword.is_active == True,
            order_column.isnot(None)
        ).order_by(order_by).limit(limit).all()
        
        return {
            "metric": metric,
            "period_days": days,
            "leaderboard": [
                {
                    "rank": idx + 1,
                    "keyword": trend.keyword_obj.keyword,
                    "keyword_id": trend.keyword_id,
                    "metric_value": getattr(trend, metric),
                    "trend_score": trend.trend_score,
                    "confidence_score": trend.confidence_score,
                    "last_analyzed": trend.date_calculated.isoformat()
                }
                for idx, trend in enumerate(trends)
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        app_logger.error(f"Error getting trends leaderboard: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/insights")
async def get_trend_insights(
    days: int = Query(7, description="Days to analyze", ge=1, le=30),
    db: Session = Depends(get_db)
):
    """Get insights and patterns from trend data"""
    try:
        from src.models.models import Trend, Keyword, Listing
        from sqlalchemy import func
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Get trends with significant growth
        high_growth_trends = db.query(Trend).join(Keyword).filter(
            Trend.date_calculated >= cutoff_date,
            Trend.growth_rate > 20,  # 20% growth
            Keyword.is_active == True
        ).order_by(desc(Trend.growth_rate)).limit(10).all()
        
        # Get trends with high velocity
        high_velocity_trends = db.query(Trend).join(Keyword).filter(
            Trend.date_calculated >= cutoff_date,
            Trend.velocity_score > 80,
            Keyword.is_active == True
        ).order_by(desc(Trend.velocity_score)).limit(10).all()
        
        # Get price trend insights
        price_insights = db.query(
            Trend.price_trend,
            func.avg(Trend.average_price).label('avg_price'),
            func.count(Trend.id).label('count'),
            func.avg(Trend.trend_score).label('avg_trend_score')
        ).filter(
            Trend.date_calculated >= cutoff_date,
            Trend.price_trend.isnot(None)
        ).group_by(Trend.price_trend).all()
        
        # Get emerging keywords (new keywords with good scores)
        emerging_keywords = db.query(Trend).join(Keyword).filter(
            Trend.date_calculated >= cutoff_date,
            Trend.trend_score > 70,
            Trend.confidence_score > 60
        ).order_by(Keyword.created_at.desc()).limit(5).all()
        
        return {
            "analysis_period": f"{days} days",
            "high_growth_opportunities": [
                {
                    "keyword": trend.keyword_obj.keyword,
                    "growth_rate": trend.growth_rate,
                    "trend_score": trend.trend_score,
                    "total_listings": trend.total_listings
                }
                for trend in high_growth_trends
            ],
            "fast_moving_trends": [
                {
                    "keyword": trend.keyword_obj.keyword,
                    "velocity_score": trend.velocity_score,
                    "trend_score": trend.trend_score
                }
                for trend in high_velocity_trends
            ],
            "price_trend_insights": [
                {
                    "price_trend": insight.price_trend,
                    "average_price": round(float(insight.avg_price), 2) if insight.avg_price else None,
                    "trend_count": insight.count,
                    "average_trend_score": round(float(insight.avg_trend_score), 2) if insight.avg_trend_score else None
                }
                for insight in price_insights
            ],
            "emerging_keywords": [
                {
                    "keyword": trend.keyword_obj.keyword,
                    "trend_score": trend.trend_score,
                    "confidence_score": trend.confidence_score,
                    "keyword_age_days": (datetime.utcnow() - trend.keyword_obj.created_at).days
                }
                for trend in emerging_keywords
            ]
        }
        
    except Exception as e:
        app_logger.error(f"Error getting trend insights: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")