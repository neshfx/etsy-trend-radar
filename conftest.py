import pytest
import asyncio
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from src.models.database import Base, get_db
from src.models.models import Keyword, Listing, Trend, ScrapingSession, EmailCampaign
from src.config.settings import settings
from main import app

# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite:///./test_etsy_trends.db"

# Create test engine and session
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    """Override database dependency for testing"""
    try:
        db = TestSessionLocal()
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test"""
    # Create all tables
    Base.metadata.create_all(bind=test_engine)
    
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()
        # Drop all tables after test
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with database override"""
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_keyword(db_session):
    """Create a sample keyword for testing"""
    keyword = Keyword(
        keyword="test jewelry",
        is_active=True,
        priority=1
    )
    db_session.add(keyword)
    db_session.commit()
    db_session.refresh(keyword)
    return keyword


@pytest.fixture
def sample_keywords(db_session):
    """Create multiple sample keywords for testing"""
    keywords = [
        Keyword(keyword="handmade jewelry", is_active=True, priority=1),
        Keyword(keyword="vintage clothing", is_active=True, priority=2),
        Keyword(keyword="home decor", is_active=False, priority=3),
    ]
    
    for keyword in keywords:
        db_session.add(keyword)
    
    db_session.commit()
    
    for keyword in keywords:
        db_session.refresh(keyword)
    
    return keywords


@pytest.fixture
def sample_scraping_session(db_session, sample_keyword):
    """Create a sample scraping session"""
    session = ScrapingSession(
        session_id="test_session_123",
        keyword_id=sample_keyword.id,
        pages_scraped=2,
        listings_found=10,
        status="completed"
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)
    return session


@pytest.fixture
def sample_listings(db_session, sample_keyword, sample_scraping_session):
    """Create sample listings for testing"""
    listings = [
        Listing(
            title="Beautiful Handmade Silver Ring",
            price=45.99,
            url="https://etsy.com/listing/123456",
            shop_name="TestJewelryShop",
            sales_count=25,
            tags=["handmade", "silver", "ring"],
            keyword_id=sample_keyword.id,
            scraping_session_id=sample_scraping_session.id,
            listing_rank=1
        ),
        Listing(
            title="Custom Gold Necklace",
            price=89.50,
            url="https://etsy.com/listing/789012",
            shop_name="GoldCrafters",
            sales_count=12,
            tags=["custom", "gold", "necklace"],
            keyword_id=sample_keyword.id,
            scraping_session_id=sample_scraping_session.id,
            listing_rank=2
        ),
        Listing(
            title="Vintage Style Earrings",
            price=32.00,
            url="https://etsy.com/listing/345678",
            shop_name="VintageVibes",
            sales_count=8,
            tags=["vintage", "earrings"],
            keyword_id=sample_keyword.id,
            scraping_session_id=sample_scraping_session.id,
            listing_rank=3
        )
    ]
    
    for listing in listings:
        db_session.add(listing)
    
    db_session.commit()
    
    for listing in listings:
        db_session.refresh(listing)
    
    return listings


@pytest.fixture
def sample_trend(db_session, sample_keyword):
    """Create a sample trend for testing"""
    trend = Trend(
        keyword_id=sample_keyword.id,
        trend_score=85.5,
        confidence_score=78.2,
        velocity_score=82.1,
        popularity_score=89.3,
        price_trend="up",
        average_price=45.99,
        total_listings=156,
        total_sales=423,
        growth_rate=25.8,
        analysis_period_days=7
    )
    db_session.add(trend)
    db_session.commit()
    db_session.refresh(trend)
    return trend


@pytest.fixture
def sample_email_campaign(db_session, sample_trend):
    """Create a sample email campaign for testing"""
    campaign = EmailCampaign(
        campaign_id="test_campaign_123",
        subject="Test Daily Trends",
        recipient_email="test@example.com",
        provider="beehiiv",
        status="sent",
        trends_included=[sample_trend.id]
    )
    db_session.add(campaign)
    db_session.commit()
    db_session.refresh(campaign)
    return campaign


# Mock fixtures for external services
@pytest.fixture
def mock_playwright_scraper(monkeypatch):
    """Mock Playwright scraper for testing"""
    async def mock_scrape_etsy_search(self, keyword, max_pages=3):
        return [
            {
                'title': f'Mock listing for {keyword}',
                'price': 25.99,
                'url': f'https://etsy.com/listing/mock-{keyword.replace(" ", "-")}',
                'shop_name': 'MockShop',
                'sales_count': 10,
                'tags': ['mock', 'test'],
                'listing_rank': 1,
                'image_url': 'https://example.com/image.jpg',
                'is_promoted': False,
                'keyword': keyword
            }
        ]
    
    from src.services.scraper import EtsyScraper
    monkeypatch.setattr(EtsyScraper, 'scrape_etsy_search', mock_scrape_etsy_search)


@pytest.fixture
def mock_email_service(monkeypatch):
    """Mock email service for testing"""
    async def mock_send_via_beehiiv(self, subject, html_content, recipient):
        return {
            "success": True,
            "provider": "beehiiv",
            "response": {"id": "mock_campaign_123"}
        }
    
    async def mock_send_via_mailerlite(self, subject, html_content, recipient):
        return {
            "success": True,
            "provider": "mailerlite",
            "campaign_id": "mock_campaign_456",
            "response": {"status": "sent"}
        }
    
    from src.services.email_service import EmailService
    monkeypatch.setattr(EmailService, '_send_via_beehiiv', mock_send_via_beehiiv)
    monkeypatch.setattr(EmailService, '_send_via_mailerlite', mock_send_via_mailerlite)