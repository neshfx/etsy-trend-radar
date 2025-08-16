import pytest
from unittest.mock import AsyncMock, patch

from src.services.email_service import EmailService
from src.models.models import TrendResponse, Keyword


class TestEmailService:
    """Test EmailService functionality"""
    
    @pytest.mark.asyncio
    async def test_send_daily_trends_email_success(self, db_session, mock_email_service):
        """Test sending daily trends email successfully"""
        email_service = EmailService(db_session)
        
        # Create sample trend
        keyword = Keyword(id=1, keyword="test jewelry")
        trends = [
            TrendResponse(
                id=1,
                keyword_id=1,
                keyword_obj=keyword,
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
                date_calculated=pytest.importorskip("datetime").datetime.utcnow()
            )
        ]
        
        result = await email_service.send_daily_trends_email(trends, "test@example.com")
        
        assert result["status"] == "sent"
        assert result["trends_count"] == 1
        assert result["recipient"] == "test@example.com"
        assert "campaign_id" in result
        
    @pytest.mark.asyncio
    async def test_send_daily_trends_email_no_trends(self, db_session):
        """Test sending email with no trends"""
        email_service = EmailService(db_session)
        
        result = await email_service.send_daily_trends_email([], "test@example.com")
        
        assert result["status"] == "skipped"
        assert result["reason"] == "no_trends"
        
    def test_prepare_email_data(self, db_session):
        """Test preparing email template data"""
        email_service = EmailService(db_session)
        
        keyword = Keyword(id=1, keyword="test jewelry")
        trends = [
            TrendResponse(
                id=1,
                keyword_id=1,
                keyword_obj=keyword,
                trend_score=85.5,
                average_price=45.99,
                total_listings=100,
                date_calculated=pytest.importorskip("datetime").datetime.utcnow()
            ),
            TrendResponse(
                id=2,
                keyword_id=1,
                keyword_obj=keyword,
                trend_score=75.0,
                average_price=35.50,
                total_listings=80,
                date_calculated=pytest.importorskip("datetime").datetime.utcnow()
            )
        ]
        
        data = email_service._prepare_email_data(trends)
        
        assert "date_formatted" in data
        assert "generation_time" in data
        assert data["total_listings"] == 180
        assert data["avg_price"] == 40.745  # Average of 45.99 and 35.50
        assert data["avg_trend_score"] == 80.25  # Average of 85.5 and 75.0
        
    @pytest.mark.asyncio
    async def test_send_via_beehiiv_success(self, db_session):
        """Test sending email via Beehiiv API"""
        email_service = EmailService(db_session)
        
        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = AsyncMock()
            mock_response.status = 201
            mock_response.json = AsyncMock(return_value={"id": "test_post_123"})
            mock_post.return_value.__aenter__.return_value = mock_response
            
            result = await email_service._send_via_beehiiv(
                "Test Subject",
                "<html>Test Content</html>",
                "test@example.com"
            )
            
            assert result["success"] is True
            assert result["provider"] == "beehiiv"
            assert "response" in result
            
    @pytest.mark.asyncio
    async def test_send_via_beehiiv_failure(self, db_session):
        """Test Beehiiv API failure"""
        email_service = EmailService(db_session)
        
        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = AsyncMock()
            mock_response.status = 400
            mock_response.text = AsyncMock(return_value="Bad Request")
            mock_post.return_value.__aenter__.return_value = mock_response
            
            result = await email_service._send_via_beehiiv(
                "Test Subject",
                "<html>Test Content</html>",
                "test@example.com"
            )
            
            assert result["success"] is False
            assert result["provider"] == "beehiiv"
            assert "error" in result
            
    @pytest.mark.asyncio
    async def test_send_via_mailerlite_success(self, db_session):
        """Test sending email via MailerLite API"""
        email_service = EmailService(db_session)
        
        with patch('aiohttp.ClientSession.post') as mock_post:
            # Mock campaign creation response
            mock_create_response = AsyncMock()
            mock_create_response.status = 200
            mock_create_response.json = AsyncMock(return_value={"id": "campaign_123"})
            
            # Mock campaign send response
            mock_send_response = AsyncMock()
            mock_send_response.status = 200
            mock_send_response.json = AsyncMock(return_value={"status": "sent"})
            
            mock_post.return_value.__aenter__.side_effect = [
                mock_create_response,
                mock_send_response
            ]
            
            result = await email_service._send_via_mailerlite(
                "Test Subject",
                "<html>Test Content</html>",
                "test@example.com"
            )
            
            assert result["success"] is True
            assert result["provider"] == "mailerlite"
            assert result["campaign_id"] == "campaign_123"
            
    def test_html_to_text(self, db_session):
        """Test HTML to text conversion"""
        email_service = EmailService(db_session)
        
        html_content = """
        <html>
            <body>
                <h1>Test Title</h1>
                <p>This is a <strong>test</strong> paragraph.</p>
                <ul>
                    <li>Item 1</li>
                    <li>Item 2</li>
                </ul>
            </body>
        </html>
        """
        
        text_content = email_service._html_to_text(html_content)
        
        assert "Test Title" in text_content
        assert "test paragraph" in text_content
        assert "Item 1" in text_content
        assert "<html>" not in text_content
        assert "<strong>" not in text_content
        
    @pytest.mark.asyncio
    async def test_send_test_email(self, db_session, mock_email_service):
        """Test sending a test email"""
        email_service = EmailService(db_session)
        
        result = await email_service.send_test_email("test@example.com")
        
        assert "campaign_id" in result
        assert result["recipient"] == "test@example.com"
        
    def test_get_email_campaigns(self, db_session, sample_email_campaign):
        """Test getting email campaigns"""
        email_service = EmailService(db_session)
        
        campaigns = email_service.get_email_campaigns(days=30, limit=10)
        
        assert len(campaigns) >= 1
        campaign = campaigns[0]
        assert "campaign_id" in campaign
        assert "subject" in campaign
        assert "status" in campaign
        assert "created_at" in campaign