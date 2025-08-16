import pytest
from datetime import datetime
from sqlalchemy.exc import IntegrityError

from src.models.models import Keyword, Listing, Trend, ScrapingSession, EmailCampaign


class TestKeywordModel:
    """Test Keyword model functionality"""
    
    def test_create_keyword(self, db_session):
        """Test creating a keyword"""
        keyword = Keyword(
            keyword="test keyword",
            is_active=True,
            priority=1
        )
        db_session.add(keyword)
        db_session.commit()
        
        assert keyword.id is not None
        assert keyword.keyword == "test keyword"
        assert keyword.is_active is True
        assert keyword.priority == 1
        assert keyword.created_at is not None
        
    def test_keyword_unique_constraint(self, db_session):
        """Test that keywords must be unique"""
        keyword1 = Keyword(keyword="duplicate", is_active=True, priority=1)
        keyword2 = Keyword(keyword="duplicate", is_active=True, priority=2)
        
        db_session.add(keyword1)
        db_session.commit()
        
        db_session.add(keyword2)
        with pytest.raises(IntegrityError):
            db_session.commit()
            
    def test_keyword_defaults(self, db_session):
        """Test keyword default values"""
        keyword = Keyword(keyword="test defaults")
        db_session.add(keyword)
        db_session.commit()
        
        assert keyword.is_active is True
        assert keyword.priority == 1


class TestListingModel:
    """Test Listing model functionality"""
    
    def test_create_listing(self, db_session, sample_keyword, sample_scraping_session):
        """Test creating a listing"""
        listing = Listing(
            title="Test Listing",
            price=29.99,
            url="https://etsy.com/listing/test",
            shop_name="TestShop",
            sales_count=5,
            tags=["test", "listing"],
            keyword_id=sample_keyword.id,
            scraping_session_id=sample_scraping_session.id,
            listing_rank=1
        )
        db_session.add(listing)
        db_session.commit()
        
        assert listing.id is not None
        assert listing.title == "Test Listing"
        assert listing.price == 29.99
        assert listing.tags == ["test", "listing"]
        assert listing.date_scraped is not None
        
    def test_listing_relationships(self, db_session, sample_keyword, sample_scraping_session):
        """Test listing relationships"""
        listing = Listing(
            title="Test Relationship",
            url="https://etsy.com/test",
            keyword_id=sample_keyword.id,
            scraping_session_id=sample_scraping_session.id
        )
        db_session.add(listing)
        db_session.commit()
        db_session.refresh(listing)
        
        assert listing.keyword_obj.keyword == sample_keyword.keyword
        assert listing.scraping_session.session_id == sample_scraping_session.session_id


class TestTrendModel:
    """Test Trend model functionality"""
    
    def test_create_trend(self, db_session, sample_keyword):
        """Test creating a trend"""
        trend = Trend(
            keyword_id=sample_keyword.id,
            trend_score=75.5,
            confidence_score=80.2,
            velocity_score=70.1,
            popularity_score=85.3,
            price_trend="up",
            average_price=35.99,
            total_listings=100,
            total_sales=250,
            growth_rate=15.8,
            analysis_period_days=7
        )
        db_session.add(trend)
        db_session.commit()
        
        assert trend.id is not None
        assert trend.trend_score == 75.5
        assert trend.price_trend == "up"
        assert trend.date_calculated is not None
        
    def test_trend_relationship(self, db_session, sample_keyword):
        """Test trend relationship with keyword"""
        trend = Trend(
            keyword_id=sample_keyword.id,
            trend_score=50.0
        )
        db_session.add(trend)
        db_session.commit()
        db_session.refresh(trend)
        
        assert trend.keyword_obj.keyword == sample_keyword.keyword


class TestScrapingSessionModel:
    """Test ScrapingSession model functionality"""
    
    def test_create_scraping_session(self, db_session, sample_keyword):
        """Test creating a scraping session"""
        session = ScrapingSession(
            session_id="test_session_456",
            keyword_id=sample_keyword.id,
            pages_scraped=3,
            listings_found=15,
            status="completed"
        )
        db_session.add(session)
        db_session.commit()
        
        assert session.id is not None
        assert session.session_id == "test_session_456"
        assert session.status == "completed"
        assert session.started_at is not None
        
    def test_session_defaults(self, db_session, sample_keyword):
        """Test scraping session default values"""
        session = ScrapingSession(
            session_id="defaults_test",
            keyword_id=sample_keyword.id
        )
        db_session.add(session)
        db_session.commit()
        
        assert session.pages_scraped == 0
        assert session.listings_found == 0
        assert session.status == "running"


class TestEmailCampaignModel:
    """Test EmailCampaign model functionality"""
    
    def test_create_email_campaign(self, db_session):
        """Test creating an email campaign"""
        campaign = EmailCampaign(
            campaign_id="test_email_123",
            subject="Test Subject",
            recipient_email="test@example.com",
            provider="beehiiv",
            status="sent",
            trends_included=[1, 2, 3]
        )
        db_session.add(campaign)
        db_session.commit()
        
        assert campaign.id is not None
        assert campaign.campaign_id == "test_email_123"
        assert campaign.trends_included == [1, 2, 3]
        assert campaign.created_at is not None
        
    def test_campaign_defaults(self, db_session):
        """Test email campaign default values"""
        campaign = EmailCampaign(
            campaign_id="defaults_test",
            subject="Test",
            recipient_email="test@test.com",
            provider="mailerlite"
        )
        db_session.add(campaign)
        db_session.commit()
        
        assert campaign.status == "pending"