import pytest
import pandas as pd
from datetime import datetime, timedelta

from src.core.trend_analyzer import TrendAnalyzer
from src.models.models import Listing
from src.utils.exceptions import TrendAnalysisException


class TestTrendAnalyzer:
    """Test TrendAnalyzer functionality"""
    
    def test_analyze_trends(self, db_session, sample_keywords, sample_listings):
        """Test analyzing trends for keywords"""
        analyzer = TrendAnalyzer(db_session)
        
        trends = analyzer.analyze_trends(analysis_period_days=7, min_listings=1)
        
        # Should have at least one trend (for the keyword with listings)
        assert len(trends) >= 1
        
        # Check trend properties
        trend = trends[0]
        assert trend.trend_score >= 0
        assert trend.trend_score <= 100
        assert trend.confidence_score >= 0
        assert trend.confidence_score <= 100
        
    def test_analyze_trends_insufficient_data(self, db_session, sample_keyword):
        """Test analyzing trends with insufficient data"""
        analyzer = TrendAnalyzer(db_session)
        
        # No listings for this keyword, should return empty
        trends = analyzer.analyze_trends(analysis_period_days=7, min_listings=5)
        
        # Should not analyze keywords without enough data
        keyword_analyzed = any(t.keyword_id == sample_keyword.id for t in trends)
        assert not keyword_analyzed
        
    def test_calculate_velocity_score(self, db_session, sample_keyword):
        """Test velocity score calculation"""
        analyzer = TrendAnalyzer(db_session)
        
        # Create test data with increasing daily counts
        test_data = []
        base_date = datetime.utcnow() - timedelta(days=6)
        
        for i in range(7):
            date = base_date + timedelta(days=i)
            test_data.append({'date_scraped': date})
            
        df = pd.DataFrame(test_data)
        df['date_scraped'] = pd.to_datetime(df['date_scraped'])
        
        velocity = analyzer._calculate_velocity_score(df, 7)
        
        assert velocity >= 0
        assert velocity <= 100
        
    def test_calculate_popularity_score(self, db_session, sample_keyword):
        """Test popularity score calculation"""
        analyzer = TrendAnalyzer(db_session)
        
        test_data = [
            {'sales_count': 10, 'shop_name': 'shop1'},
            {'sales_count': 15, 'shop_name': 'shop2'},
            {'sales_count': 8, 'shop_name': 'shop3'},
            {'sales_count': 12, 'shop_name': 'shop1'},
        ]
        
        df = pd.DataFrame(test_data)
        popularity = analyzer._calculate_popularity_score(df)
        
        assert popularity >= 0
        assert popularity <= 100
        
    def test_analyze_price_trends(self, db_session, sample_keyword):
        """Test price trend analysis"""
        analyzer = TrendAnalyzer(db_session)
        
        # Test with increasing prices
        test_data = [
            {'price': 10.0},
            {'price': 12.0},
            {'price': 15.0},
            {'price': 18.0},
            {'price': 20.0},
        ]
        
        df = pd.DataFrame(test_data)
        price_analysis = analyzer._analyze_price_trends(df)
        
        assert price_analysis['trend'] in ['up', 'down', 'stable']
        assert price_analysis['average'] > 0
        assert price_analysis['volatility'] >= 0
        
    def test_calculate_growth_rate(self, db_session, sample_keyword):
        """Test growth rate calculation"""
        analyzer = TrendAnalyzer(db_session)
        
        # Create test data with growth pattern
        test_data = []
        base_date = datetime.utcnow() - timedelta(days=5)
        
        for i in range(6):
            date = base_date + timedelta(days=i)
            test_data.append({'date_scraped': date})
            
        df = pd.DataFrame(test_data)
        df['date_scraped'] = pd.to_datetime(df['date_scraped'])
        
        growth_rate = analyzer._calculate_growth_rate(df, 6)
        
        assert isinstance(growth_rate, float)
        assert growth_rate >= -100  # Can't shrink more than 100%
        
    def test_calculate_confidence_score(self, db_session, sample_keyword):
        """Test confidence score calculation"""
        analyzer = TrendAnalyzer(db_session)
        
        # Create test data spanning multiple days
        test_data = []
        base_date = datetime.utcnow() - timedelta(days=6)
        
        for i in range(7):
            date = base_date + timedelta(days=i)
            test_data.extend([
                {'date_scraped': date},
                {'date_scraped': date},
                {'date_scraped': date}
            ])
            
        df = pd.DataFrame(test_data)
        df['date_scraped'] = pd.to_datetime(df['date_scraped'])
        
        confidence = analyzer._calculate_confidence_score(df, 7)
        
        assert confidence >= 0
        assert confidence <= 100
        
    def test_calculate_composite_trend_score(self, db_session, sample_keyword):
        """Test composite trend score calculation"""
        analyzer = TrendAnalyzer(db_session)
        
        score = analyzer._calculate_composite_trend_score(
            velocity=70.0,
            popularity=80.0,
            growth_rate=25.0,
            confidence=75.0
        )
        
        assert score >= 0
        assert score <= 100
        
    def test_assess_data_quality(self, db_session, sample_keyword):
        """Test data quality assessment"""
        analyzer = TrendAnalyzer(db_session)
        
        # Test with good quality data
        good_data = pd.DataFrame([
            {'price': 10.0, 'sales_count': 5, 'shop_name': 'shop1'},
            {'price': 12.0, 'sales_count': 8, 'shop_name': 'shop2'},
            {'price': 15.0, 'sales_count': 3, 'shop_name': 'shop3'},
        ])
        
        quality_score = analyzer._assess_data_quality(good_data)
        assert quality_score > 90  # Should be high quality
        
        # Test with poor quality data (lots of missing values)
        poor_data = pd.DataFrame([
            {'price': None, 'sales_count': None, 'shop_name': None},
            {'price': 12.0, 'sales_count': None, 'shop_name': 'shop2'},
            {'price': None, 'sales_count': 3, 'shop_name': None},
        ])
        
        quality_score_poor = analyzer._assess_data_quality(poor_data)
        assert quality_score_poor < quality_score  # Should be lower quality
        
    def test_get_top_trends(self, db_session, sample_trend):
        """Test getting top trends"""
        analyzer = TrendAnalyzer(db_session)
        
        trends = analyzer.get_top_trends(limit=5, days=1)
        
        assert len(trends) >= 1
        assert trends[0].trend_score >= 0
        
    def test_get_trend_history(self, db_session, sample_keyword, sample_trend):
        """Test getting trend history for a keyword"""
        analyzer = TrendAnalyzer(db_session)
        
        history = analyzer.get_trend_history(sample_keyword.id, days=30)
        
        assert len(history) >= 1
        assert 'date' in history[0]
        assert 'trend_score' in history[0]
        
    def test_analyze_keyword_trend_no_data(self, db_session, sample_keyword):
        """Test analyzing keyword with no listing data"""
        analyzer = TrendAnalyzer(db_session)
        
        result = analyzer._analyze_keyword_trend(sample_keyword.id, 7, 5)
        
        # Should return None due to insufficient data
        assert result is None
        
    def test_analyze_keyword_trend_with_data(self, db_session, sample_keyword, sample_listings):
        """Test analyzing keyword with sufficient data"""
        analyzer = TrendAnalyzer(db_session)
        
        result = analyzer._analyze_keyword_trend(sample_keyword.id, 7, 1)
        
        assert result is not None
        assert 'trend_score' in result
        assert 'confidence_score' in result
        assert 'metadata' in result
        assert result['total_listings'] == 3