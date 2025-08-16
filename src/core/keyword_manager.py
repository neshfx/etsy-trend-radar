from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime, timedelta

from src.models.models import Keyword, Listing, Trend, KeywordCreate, KeywordResponse
from src.utils.logger import app_logger
from src.utils.exceptions import DatabaseException
from src.config.settings import settings


class KeywordManager:
    """Service for managing keywords and their performance"""
    
    def __init__(self, db: Session):
        self.db = db
        
    def create_keyword(self, keyword_data: KeywordCreate) -> KeywordResponse:
        """Create a new keyword"""
        try:
            # Check if keyword already exists
            existing = self.db.query(Keyword).filter(
                func.lower(Keyword.keyword) == keyword_data.keyword.lower()
            ).first()
            
            if existing:
                raise DatabaseException(f"Keyword '{keyword_data.keyword}' already exists")
                
            keyword = Keyword(
                keyword=keyword_data.keyword.strip(),
                is_active=keyword_data.is_active,
                priority=keyword_data.priority
            )
            
            self.db.add(keyword)
            self.db.commit()
            self.db.refresh(keyword)
            
            app_logger.info(f"Created new keyword: {keyword.keyword}")
            return KeywordResponse.from_orm(keyword)
            
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error creating keyword: {e}")
            raise DatabaseException(f"Failed to create keyword: {e}")
            
    def get_keywords(self, active_only: bool = False, limit: Optional[int] = None) -> List[KeywordResponse]:
        """Get all keywords with optional filtering"""
        try:
            query = self.db.query(Keyword)
            
            if active_only:
                query = query.filter(Keyword.is_active == True)
                
            query = query.order_by(Keyword.priority, Keyword.created_at)
            
            if limit:
                query = query.limit(limit)
                
            keywords = query.all()
            return [KeywordResponse.from_orm(kw) for kw in keywords]
            
        except Exception as e:
            app_logger.error(f"Error fetching keywords: {e}")
            raise DatabaseException(f"Failed to fetch keywords: {e}")
            
    def get_keyword_by_id(self, keyword_id: int) -> Optional[KeywordResponse]:
        """Get a specific keyword by ID"""
        try:
            keyword = self.db.query(Keyword).filter(Keyword.id == keyword_id).first()
            return KeywordResponse.from_orm(keyword) if keyword else None
            
        except Exception as e:
            app_logger.error(f"Error fetching keyword {keyword_id}: {e}")
            raise DatabaseException(f"Failed to fetch keyword: {e}")
            
    def update_keyword(self, keyword_id: int, keyword_data: KeywordCreate) -> Optional[KeywordResponse]:
        """Update an existing keyword"""
        try:
            keyword = self.db.query(Keyword).filter(Keyword.id == keyword_id).first()
            
            if not keyword:
                return None
                
            # Check for duplicate keyword (excluding current)
            existing = self.db.query(Keyword).filter(
                func.lower(Keyword.keyword) == keyword_data.keyword.lower(),
                Keyword.id != keyword_id
            ).first()
            
            if existing:
                raise DatabaseException(f"Keyword '{keyword_data.keyword}' already exists")
                
            keyword.keyword = keyword_data.keyword.strip()
            keyword.is_active = keyword_data.is_active
            keyword.priority = keyword_data.priority
            keyword.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(keyword)
            
            app_logger.info(f"Updated keyword: {keyword.keyword}")
            return KeywordResponse.from_orm(keyword)
            
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error updating keyword {keyword_id}: {e}")
            raise DatabaseException(f"Failed to update keyword: {e}")
            
    def delete_keyword(self, keyword_id: int) -> bool:
        """Delete a keyword and all associated data"""
        try:
            keyword = self.db.query(Keyword).filter(Keyword.id == keyword_id).first()
            
            if not keyword:
                return False
                
            keyword_name = keyword.keyword
            
            # Delete associated data (cascading deletes)
            # Note: In production, you might want to soft delete or archive
            self.db.query(Listing).filter(Listing.keyword_id == keyword_id).delete()
            self.db.query(Trend).filter(Trend.keyword_id == keyword_id).delete()
            
            self.db.delete(keyword)
            self.db.commit()
            
            app_logger.info(f"Deleted keyword: {keyword_name}")
            return True
            
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error deleting keyword {keyword_id}: {e}")
            raise DatabaseException(f"Failed to delete keyword: {e}")
            
    def toggle_keyword_status(self, keyword_id: int) -> Optional[KeywordResponse]:
        """Toggle active status of a keyword"""
        try:
            keyword = self.db.query(Keyword).filter(Keyword.id == keyword_id).first()
            
            if not keyword:
                return None
                
            keyword.is_active = not keyword.is_active
            keyword.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(keyword)
            
            status = "activated" if keyword.is_active else "deactivated"
            app_logger.info(f"Keyword '{keyword.keyword}' {status}")
            
            return KeywordResponse.from_orm(keyword)
            
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error toggling keyword {keyword_id}: {e}")
            raise DatabaseException(f"Failed to toggle keyword status: {e}")
            
    def get_keyword_statistics(self, keyword_id: int, days: int = 30) -> Dict[str, Any]:
        """Get statistics for a specific keyword"""
        try:
            keyword = self.db.query(Keyword).filter(Keyword.id == keyword_id).first()
            
            if not keyword:
                raise DatabaseException(f"Keyword with ID {keyword_id} not found")
                
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Get listing statistics
            listings_query = self.db.query(Listing).filter(
                Listing.keyword_id == keyword_id,
                Listing.date_scraped >= cutoff_date
            )
            
            total_listings = listings_query.count()
            
            # Price statistics
            price_stats = self.db.query(
                func.avg(Listing.price).label('avg_price'),
                func.min(Listing.price).label('min_price'),
                func.max(Listing.price).label('max_price')
            ).filter(
                Listing.keyword_id == keyword_id,
                Listing.date_scraped >= cutoff_date,
                Listing.price.isnot(None)
            ).first()
            
            # Sales statistics
            sales_stats = self.db.query(
                func.avg(Listing.sales_count).label('avg_sales'),
                func.sum(Listing.sales_count).label('total_sales')
            ).filter(
                Listing.keyword_id == keyword_id,
                Listing.date_scraped >= cutoff_date,
                Listing.sales_count.isnot(None)
            ).first()
            
            # Recent trends
            recent_trends = self.db.query(Trend).filter(
                Trend.keyword_id == keyword_id,
                Trend.date_calculated >= cutoff_date
            ).order_by(desc(Trend.date_calculated)).limit(5).all()
            
            # Top shops
            top_shops = self.db.query(
                Listing.shop_name,
                func.count(Listing.id).label('listing_count'),
                func.avg(Listing.price).label('avg_price')
            ).filter(
                Listing.keyword_id == keyword_id,
                Listing.date_scraped >= cutoff_date,
                Listing.shop_name.isnot(None)
            ).group_by(Listing.shop_name).order_by(
                desc(func.count(Listing.id))
            ).limit(10).all()
            
            return {
                "keyword": keyword.keyword,
                "keyword_id": keyword_id,
                "period_days": days,
                "total_listings": total_listings,
                "price_statistics": {
                    "average": float(price_stats.avg_price) if price_stats.avg_price else None,
                    "minimum": float(price_stats.min_price) if price_stats.min_price else None,
                    "maximum": float(price_stats.max_price) if price_stats.max_price else None
                },
                "sales_statistics": {
                    "average_sales_per_listing": float(sales_stats.avg_sales) if sales_stats.avg_sales else None,
                    "total_sales": int(sales_stats.total_sales) if sales_stats.total_sales else None
                },
                "recent_trends": [
                    {
                        "trend_score": trend.trend_score,
                        "confidence_score": trend.confidence_score,
                        "date_calculated": trend.date_calculated.isoformat()
                    } for trend in recent_trends
                ],
                "top_shops": [
                    {
                        "shop_name": shop.shop_name,
                        "listing_count": shop.listing_count,
                        "average_price": float(shop.avg_price) if shop.avg_price else None
                    } for shop in top_shops
                ]
            }
            
        except Exception as e:
            app_logger.error(f"Error getting keyword statistics: {e}")
            raise DatabaseException(f"Failed to get keyword statistics: {e}")
            
    def initialize_default_keywords(self) -> List[KeywordResponse]:
        """Initialize keywords from configuration if none exist"""
        try:
            existing_count = self.db.query(Keyword).count()
            
            if existing_count > 0:
                app_logger.info(f"Keywords already exist ({existing_count}), skipping initialization")
                return self.get_keywords()
                
            default_keywords = settings.get_keywords_list()
            created_keywords = []
            
            for idx, keyword_text in enumerate(default_keywords, 1):
                try:
                    keyword_data = KeywordCreate(
                        keyword=keyword_text,
                        is_active=True,
                        priority=1 if idx <= 3 else 2  # First 3 get high priority
                    )
                    created_keyword = self.create_keyword(keyword_data)
                    created_keywords.append(created_keyword)
                    
                except Exception as e:
                    app_logger.warning(f"Failed to create default keyword '{keyword_text}': {e}")
                    
            app_logger.info(f"Initialized {len(created_keywords)} default keywords")
            return created_keywords
            
        except Exception as e:
            app_logger.error(f"Error initializing default keywords: {e}")
            raise DatabaseException(f"Failed to initialize default keywords: {e}")
            
    def bulk_update_priority(self, keyword_priorities: Dict[int, int]) -> List[KeywordResponse]:
        """Update priorities for multiple keywords"""
        try:
            updated_keywords = []
            
            for keyword_id, priority in keyword_priorities.items():
                keyword = self.db.query(Keyword).filter(Keyword.id == keyword_id).first()
                
                if keyword:
                    keyword.priority = priority
                    keyword.updated_at = datetime.utcnow()
                    updated_keywords.append(keyword)
                    
            self.db.commit()
            
            app_logger.info(f"Updated priorities for {len(updated_keywords)} keywords")
            return [KeywordResponse.from_orm(kw) for kw in updated_keywords]
            
        except Exception as e:
            self.db.rollback()
            app_logger.error(f"Error bulk updating priorities: {e}")
            raise DatabaseException(f"Failed to bulk update priorities: {e}")