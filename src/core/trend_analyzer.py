import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from datetime import datetime, timedelta
from statistics import mean, stdev
import math

from src.models.models import Listing, Trend, Keyword, TrendCreate, TrendResponse
from src.utils.logger import app_logger
from src.utils.exceptions import TrendAnalysisException
from src.config.settings import settings


class TrendAnalyzer:
    """Advanced trend analysis service with statistical methods"""
    
    def __init__(self, db: Session):
        self.db = db
        
    def analyze_trends(self, analysis_period_days: int = 7, min_listings: int = 5) -> List[TrendResponse]:
        """
        Analyze trends for all active keywords
        
        Args:
            analysis_period_days: Number of days to analyze
            min_listings: Minimum listings required for analysis
            
        Returns:
            List of trend analysis results
        """
        try:
            active_keywords = self.db.query(Keyword).filter(Keyword.is_active == True).all()
            
            if not active_keywords:
                app_logger.warning("No active keywords found for trend analysis")
                return []
                
            trend_results = []
            
            for keyword in active_keywords:
                try:
                    trend_data = self._analyze_keyword_trend(
                        keyword.id, 
                        analysis_period_days, 
                        min_listings
                    )
                    
                    if trend_data:
                        # Save trend to database
                        trend = Trend(
                            keyword_id=keyword.id,
                            trend_score=trend_data['trend_score'],
                            confidence_score=trend_data['confidence_score'],
                            velocity_score=trend_data['velocity_score'],
                            popularity_score=trend_data['popularity_score'],
                            price_trend=trend_data['price_trend'],
                            average_price=trend_data['average_price'],
                            total_listings=trend_data['total_listings'],
                            total_sales=trend_data['total_sales'],
                            growth_rate=trend_data['growth_rate'],
                            analysis_period_days=analysis_period_days,
                            metadata=trend_data['metadata']
                        )
                        
                        self.db.add(trend)
                        self.db.commit()
                        self.db.refresh(trend)
                        
                        # Add keyword info for response
                        trend.keyword_obj = keyword
                        trend_results.append(TrendResponse.from_orm(trend))
                        
                        app_logger.info(f"Analyzed trend for '{keyword.keyword}': score {trend_data['trend_score']:.2f}")
                        
                except Exception as e:
                    app_logger.error(f"Error analyzing trend for keyword '{keyword.keyword}': {e}")
                    continue
                    
            # Sort by trend score
            trend_results.sort(key=lambda x: x.trend_score, reverse=True)
            
            app_logger.info(f"Completed trend analysis: {len(trend_results)} keywords analyzed")
            return trend_results
            
        except Exception as e:
            app_logger.error(f"Error in trend analysis: {e}")
            raise TrendAnalysisException(f"Failed to analyze trends: {e}")
            
    def _analyze_keyword_trend(self, keyword_id: int, days: int, min_listings: int) -> Optional[Dict[str, Any]]:
        """Analyze trend for a single keyword"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Get recent listings
            listings = self.db.query(Listing).filter(
                Listing.keyword_id == keyword_id,
                Listing.date_scraped >= cutoff_date
            ).order_by(Listing.date_scraped).all()
            
            if len(listings) < min_listings:
                app_logger.debug(f"Insufficient data for keyword {keyword_id}: {len(listings)} listings")
                return None
                
            # Convert to DataFrame for analysis
            data = []
            for listing in listings:
                data.append({
                    'date_scraped': listing.date_scraped,
                    'price': listing.price,
                    'sales_count': listing.sales_count or 0,
                    'shop_name': listing.shop_name,
                    'is_promoted': listing.is_promoted
                })
                
            df = pd.DataFrame(data)
            df['date_scraped'] = pd.to_datetime(df['date_scraped'])
            
            # Calculate various trend metrics
            velocity_score = self._calculate_velocity_score(df, days)
            popularity_score = self._calculate_popularity_score(df)
            price_analysis = self._analyze_price_trends(df)
            growth_rate = self._calculate_growth_rate(df, days)
            confidence_score = self._calculate_confidence_score(df, days)
            
            # Calculate composite trend score
            trend_score = self._calculate_composite_trend_score(
                velocity_score, popularity_score, growth_rate, confidence_score
            )
            
            return {
                'trend_score': trend_score,
                'confidence_score': confidence_score,
                'velocity_score': velocity_score,
                'popularity_score': popularity_score,
                'price_trend': price_analysis['trend'],
                'average_price': price_analysis['average'],
                'total_listings': len(listings),
                'total_sales': int(df['sales_count'].sum()),
                'growth_rate': growth_rate,
                'metadata': {
                    'analysis_date': datetime.utcnow().isoformat(),
                    'unique_shops': df['shop_name'].nunique(),
                    'promoted_listings': int(df['is_promoted'].sum()),
                    'price_volatility': price_analysis['volatility'],
                    'data_quality_score': self._assess_data_quality(df)
                }
            }
            
        except Exception as e:
            app_logger.error(f"Error analyzing keyword {keyword_id}: {e}")
            return None
            
    def _calculate_velocity_score(self, df: pd.DataFrame, days: int) -> float:
        """Calculate how quickly listings are appearing (velocity)"""
        try:
            # Group by date and count listings per day
            daily_counts = df.groupby(df['date_scraped'].dt.date).size()
            
            if len(daily_counts) < 2:
                return 0.0
                
            # Calculate rate of change
            recent_period = min(3, len(daily_counts) // 2)
            recent_avg = daily_counts.tail(recent_period).mean()
            earlier_avg = daily_counts.head(len(daily_counts) - recent_period).mean()
            
            if earlier_avg == 0:
                return min(recent_avg * 10, 100.0)  # Cap at 100
                
            velocity = ((recent_avg - earlier_avg) / earlier_avg) * 100
            
            # Normalize to 0-100 scale
            return max(0, min(velocity + 50, 100))
            
        except Exception as e:
            app_logger.warning(f"Error calculating velocity score: {e}")
            return 0.0
            
    def _calculate_popularity_score(self, df: pd.DataFrame) -> float:
        """Calculate popularity based on sales and listing count"""
        try:
            total_listings = len(df)
            total_sales = df['sales_count'].sum()
            unique_shops = df['shop_name'].nunique()
            
            # Base score from listing volume
            listing_score = min(total_listings / 10, 30)  # Max 30 points
            
            # Sales score
            avg_sales = df['sales_count'].mean() if total_sales > 0 else 0
            sales_score = min(avg_sales / 50, 40)  # Max 40 points
            
            # Shop diversity score (more shops = healthier trend)
            diversity_score = min(unique_shops / max(total_listings / 5, 1), 30)  # Max 30 points
            
            return listing_score + sales_score + diversity_score
            
        except Exception as e:
            app_logger.warning(f"Error calculating popularity score: {e}")
            return 0.0
            
    def _analyze_price_trends(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze price trends and volatility"""
        try:
            prices = df['price'].dropna()
            
            if len(prices) == 0:
                return {
                    'trend': 'unknown',
                    'average': None,
                    'volatility': 0.0
                }
                
            average_price = prices.mean()
            
            # Calculate price trend
            if len(prices) >= 5:
                # Split into early and recent periods
                mid_point = len(prices) // 2
                early_avg = prices.iloc[:mid_point].mean()
                recent_avg = prices.iloc[mid_point:].mean()
                
                price_change_pct = ((recent_avg - early_avg) / early_avg) * 100 if early_avg > 0 else 0
                
                if price_change_pct > 5:
                    trend = 'up'
                elif price_change_pct < -5:
                    trend = 'down'
                else:
                    trend = 'stable'
            else:
                trend = 'stable'
                
            # Calculate volatility (coefficient of variation)
            volatility = (prices.std() / average_price) * 100 if average_price > 0 else 0
            
            return {
                'trend': trend,
                'average': float(average_price),
                'volatility': float(volatility)
            }
            
        except Exception as e:
            app_logger.warning(f"Error analyzing price trends: {e}")
            return {
                'trend': 'unknown',
                'average': None,
                'volatility': 0.0
            }
            
    def _calculate_growth_rate(self, df: pd.DataFrame, days: int) -> float:
        """Calculate growth rate of listings over time"""
        try:
            # Group by date and calculate cumulative growth
            daily_counts = df.groupby(df['date_scraped'].dt.date).size().cumsum()
            
            if len(daily_counts) < 2:
                return 0.0
                
            # Calculate compound daily growth rate
            start_value = daily_counts.iloc[0]
            end_value = daily_counts.iloc[-1]
            periods = len(daily_counts) - 1
            
            if start_value == 0 or periods == 0:
                return 0.0
                
            growth_rate = ((end_value / start_value) ** (1 / periods) - 1) * 100
            
            # Annualize the growth rate
            annualized_growth = ((1 + growth_rate / 100) ** 365 - 1) * 100
            
            return float(min(max(annualized_growth, -100), 1000))  # Cap between -100% and 1000%
            
        except Exception as e:
            app_logger.warning(f"Error calculating growth rate: {e}")
            return 0.0
            
    def _calculate_confidence_score(self, df: pd.DataFrame, days: int) -> float:
        """Calculate confidence in the trend analysis"""
        try:
            data_points = len(df)
            time_span = (df['date_scraped'].max() - df['date_scraped'].min()).days + 1
            
            # Data volume score (more data = higher confidence)
            volume_score = min(data_points / 20, 40)  # Max 40 points
            
            # Time coverage score (better time distribution = higher confidence)
            coverage_score = min((time_span / days) * 30, 30)  # Max 30 points
            
            # Data consistency score
            daily_counts = df.groupby(df['date_scraped'].dt.date).size()
            if len(daily_counts) > 1:
                consistency = 1 - (daily_counts.std() / daily_counts.mean()) if daily_counts.mean() > 0 else 0
                consistency_score = consistency * 30  # Max 30 points
            else:
                consistency_score = 0
                
            return max(0, min(volume_score + coverage_score + consistency_score, 100))
            
        except Exception as e:
            app_logger.warning(f"Error calculating confidence score: {e}")
            return 0.0
            
    def _calculate_composite_trend_score(self, velocity: float, popularity: float, 
                                       growth_rate: float, confidence: float) -> float:
        """Calculate composite trend score from individual metrics"""
        try:
            # Normalize growth rate to 0-100 scale
            normalized_growth = max(0, min((growth_rate + 50) * 2, 100))
            
            # Weighted combination of scores
            weights = {
                'velocity': 0.25,
                'popularity': 0.35,
                'growth': 0.25,
                'confidence': 0.15
            }
            
            composite_score = (
                velocity * weights['velocity'] +
                popularity * weights['popularity'] +
                normalized_growth * weights['growth'] +
                confidence * weights['confidence']
            )
            
            return float(max(0, min(composite_score, 100)))
            
        except Exception as e:
            app_logger.warning(f"Error calculating composite score: {e}")
            return 0.0
            
    def _assess_data_quality(self, df: pd.DataFrame) -> float:
        """Assess the quality of data for trend analysis"""
        try:
            total_records = len(df)
            
            # Check for missing values
            missing_price = df['price'].isna().sum()
            missing_sales = df['sales_count'].isna().sum()
            missing_shop = df['shop_name'].isna().sum()
            
            # Calculate completeness scores
            price_completeness = (total_records - missing_price) / total_records
            sales_completeness = (total_records - missing_sales) / total_records
            shop_completeness = (total_records - missing_shop) / total_records
            
            # Overall data quality score
            quality_score = (
                price_completeness * 0.4 +
                sales_completeness * 0.3 +
                shop_completeness * 0.3
            ) * 100
            
            return float(quality_score)
            
        except Exception as e:
            app_logger.warning(f"Error assessing data quality: {e}")
            return 0.0
            
    def get_top_trends(self, limit: int = 10, days: int = 1) -> List[TrendResponse]:
        """Get top trending keywords from recent analysis"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Get recent trends, one per keyword (latest)
            subquery = self.db.query(
                Trend.keyword_id,
                func.max(Trend.date_calculated).label('latest_date')
            ).filter(
                Trend.date_calculated >= cutoff_date
            ).group_by(Trend.keyword_id).subquery()
            
            trends = self.db.query(Trend).join(
                subquery,
                and_(
                    Trend.keyword_id == subquery.c.keyword_id,
                    Trend.date_calculated == subquery.c.latest_date
                )
            ).join(Keyword).filter(
                Keyword.is_active == True
            ).order_by(desc(Trend.trend_score)).limit(limit).all()
            
            return [TrendResponse.from_orm(trend) for trend in trends]
            
        except Exception as e:
            app_logger.error(f"Error getting top trends: {e}")
            raise TrendAnalysisException(f"Failed to get top trends: {e}")
            
    def get_trend_history(self, keyword_id: int, days: int = 30) -> List[Dict[str, Any]]:
        """Get trend history for a specific keyword"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            trends = self.db.query(Trend).filter(
                Trend.keyword_id == keyword_id,
                Trend.date_calculated >= cutoff_date
            ).order_by(Trend.date_calculated).all()
            
            return [
                {
                    'date': trend.date_calculated.isoformat(),
                    'trend_score': trend.trend_score,
                    'confidence_score': trend.confidence_score,
                    'velocity_score': trend.velocity_score,
                    'popularity_score': trend.popularity_score,
                    'growth_rate': trend.growth_rate
                }
                for trend in trends
            ]
            
        except Exception as e:
            app_logger.error(f"Error getting trend history: {e}")
            raise TrendAnalysisException(f"Failed to get trend history: {e}")