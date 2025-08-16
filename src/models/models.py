from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional, List, Dict, Any

from .database import Base


class Keyword(Base):
    __tablename__ = "keywords"
    
    id = Column(Integer, primary_key=True, index=True)
    keyword = Column(String(255), unique=True, index=True, nullable=False)
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=1)  # 1=high, 2=medium, 3=low
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    listings = relationship("Listing", back_populates="keyword_obj")
    trends = relationship("Trend", back_populates="keyword_obj")


class Listing(Base):
    __tablename__ = "listings"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    price = Column(Float, nullable=True)
    url = Column(Text, nullable=False)
    shop_name = Column(String(255), nullable=True)
    sales_count = Column(Integer, nullable=True)
    tags = Column(JSON, nullable=True)  # Store as JSON array
    keyword_id = Column(Integer, ForeignKey("keywords.id"), nullable=False)
    scraping_session_id = Column(Integer, ForeignKey("scraping_sessions.id"), nullable=False)
    listing_rank = Column(Integer, nullable=True)  # Position in search results
    image_url = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    is_promoted = Column(Boolean, default=False)
    date_scraped = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    keyword_obj = relationship("Keyword", back_populates="listings")
    scraping_session = relationship("ScrapingSession", back_populates="listings")


class ScrapingSession(Base):
    __tablename__ = "scraping_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, index=True, nullable=False)
    keyword_id = Column(Integer, ForeignKey("keywords.id"), nullable=False)
    pages_scraped = Column(Integer, default=0)
    listings_found = Column(Integer, default=0)
    status = Column(String(50), default="running")  # running, completed, failed
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    keyword_obj = relationship("Keyword")
    listings = relationship("Listing", back_populates="scraping_session")


class Trend(Base):
    __tablename__ = "trends"
    
    id = Column(Integer, primary_key=True, index=True)
    keyword_id = Column(Integer, ForeignKey("keywords.id"), nullable=False)
    trend_score = Column(Float, nullable=False)
    confidence_score = Column(Float, nullable=True)
    velocity_score = Column(Float, nullable=True)  # Rate of change
    popularity_score = Column(Float, nullable=True)  # Absolute popularity
    price_trend = Column(String(20), nullable=True)  # up, down, stable
    average_price = Column(Float, nullable=True)
    total_listings = Column(Integer, nullable=True)
    total_sales = Column(Integer, nullable=True)
    growth_rate = Column(Float, nullable=True)  # Percentage growth
    analysis_period_days = Column(Integer, default=7)
    analysis_metadata = Column(JSON, nullable=True)  # Additional analysis data
    date_calculated = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    keyword_obj = relationship("Keyword", back_populates="trends")


class EmailCampaign(Base):
    __tablename__ = "email_campaigns"
    
    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(String(100), unique=True, index=True, nullable=False)
    subject = Column(String(255), nullable=False)
    recipient_email = Column(String(255), nullable=False)
    provider = Column(String(50), nullable=False)  # beehiiv, mailerlite
    status = Column(String(50), default="pending")  # pending, sent, failed
    trends_included = Column(JSON, nullable=True)  # List of trend IDs
    template_data = Column(JSON, nullable=True)  # Data used in template
    provider_response = Column(JSON, nullable=True)  # Response from email provider
    error_message = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# Pydantic models for API
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class KeywordBase(BaseModel):
    keyword: str
    is_active: bool = True
    priority: int = 1


class KeywordCreate(KeywordBase):
    pass


class KeywordResponse(KeywordBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class ListingBase(BaseModel):
    title: str
    price: Optional[float] = None
    url: str
    shop_name: Optional[str] = None
    sales_count: Optional[int] = None
    tags: Optional[List[str]] = None
    listing_rank: Optional[int] = None
    image_url: Optional[str] = None
    description: Optional[str] = None
    is_promoted: bool = False


class ListingCreate(ListingBase):
    keyword_id: int
    scraping_session_id: int


class ListingResponse(ListingBase):
    id: int
    keyword_id: int
    scraping_session_id: int
    date_scraped: datetime
    
    class Config:
        from_attributes = True


class TrendBase(BaseModel):
    trend_score: float
    confidence_score: Optional[float] = None
    velocity_score: Optional[float] = None
    popularity_score: Optional[float] = None
    price_trend: Optional[str] = None
    average_price: Optional[float] = None
    total_listings: Optional[int] = None
    total_sales: Optional[int] = None
    growth_rate: Optional[float] = None
    analysis_period_days: int = 7
    metadata: Optional[Dict[str, Any]] = None


class TrendCreate(TrendBase):
    keyword_id: int


class TrendResponse(TrendBase):
    id: int
    keyword_id: int
    keyword_obj: KeywordResponse
    date_calculated: datetime
    
    class Config:
        from_attributes = True


class ScrapingSessionBase(BaseModel):
    session_id: str
    pages_scraped: int = 0
    listings_found: int = 0
    status: str = "running"
    error_message: Optional[str] = None


class ScrapingSessionCreate(ScrapingSessionBase):
    keyword_id: int


class ScrapingSessionResponse(ScrapingSessionBase):
    id: int
    keyword_id: int
    started_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class EmailCampaignBase(BaseModel):
    campaign_id: str
    subject: str
    recipient_email: str
    provider: str
    status: str = "pending"
    trends_included: Optional[List[int]] = None
    template_data: Optional[Dict[str, Any]] = None
    provider_response: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class EmailCampaignCreate(EmailCampaignBase):
    pass


class EmailCampaignResponse(EmailCampaignBase):
    id: int
    sent_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True