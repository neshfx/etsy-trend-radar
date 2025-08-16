import aiohttp
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
from jinja2 import Environment, BaseLoader
from sqlalchemy.orm import Session
import uuid

from src.config.settings import settings
from src.utils.logger import app_logger
from src.utils.retry import retry_with_backoff
from src.utils.exceptions import EmailServiceException
from src.models.models import EmailCampaign, TrendResponse


class TemplateLoader(BaseLoader):
    """Custom Jinja2 template loader for email templates"""
    
    def __init__(self, templates: Dict[str, str]):
        self.templates = templates
        
    def get_source(self, environment, template):
        if template in self.templates:
            source = self.templates[template]
            return source, None, lambda: True
        raise FileNotFoundError(f"Template {template} not found")


class EmailTemplates:
    """Email template definitions"""
    
    DAILY_TRENDS = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ subject }}</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f9f9f9;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
            border-radius: 10px 10px 0 0;
        }
        .header h1 {
            margin: 0;
            font-size: 28px;
        }
        .content {
            background: white;
            padding: 30px;
            border-radius: 0 0 10px 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .trend-card {
            border: 1px solid #e1e5e9;
            border-radius: 8px;
            margin: 20px 0;
            padding: 20px;
            background: #f8f9fa;
            transition: transform 0.2s;
        }
        .trend-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }
        .trend-rank {
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 5px 10px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 12px;
            margin-bottom: 10px;
        }
        .trend-keyword {
            font-size: 20px;
            font-weight: bold;
            margin: 10px 0;
            color: #2c3e50;
        }
        .trend-score {
            font-size: 24px;
            font-weight: bold;
            color: #27ae60;
            margin: 5px 0;
        }
        .trend-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 15px;
            margin: 15px 0;
        }
        .stat-item {
            text-align: center;
            padding: 10px;
            background: white;
            border-radius: 5px;
            border: 1px solid #e1e5e9;
        }
        .stat-value {
            font-size: 18px;
            font-weight: bold;
            color: #2c3e50;
        }
        .stat-label {
            font-size: 12px;
            color: #7f8c8d;
            text-transform: uppercase;
        }
        .price-trend {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
        }
        .price-up { background: #e8f5e8; color: #27ae60; }
        .price-down { background: #fee; color: #e74c3c; }
        .price-stable { background: #f0f3ff; color: #3498db; }
        .footer {
            text-align: center;
            margin-top: 30px;
            padding: 20px;
            color: #7f8c8d;
            font-size: 12px;
        }
        .cta-button {
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 10px 20px;
            text-decoration: none;
            border-radius: 5px;
            margin: 10px 0;
        }
        .summary-stats {
            background: #e8f4fd;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 30px;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 20px;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🔥 {{ subject }}</h1>
        <p>{{ date_formatted }} • Top {{ trends|length }} Trending Products</p>
    </div>
    
    <div class="content">
        <div class="summary-stats">
            <div class="stat-item">
                <div class="stat-value">{{ trends|length }}</div>
                <div class="stat-label">Trending Keywords</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">{{ total_listings }}</div>
                <div class="stat-label">Total Listings</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${{ avg_price|round(2) }}</div>
                <div class="stat-label">Avg Price</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">{{ avg_trend_score|round(1) }}</div>
                <div class="stat-label">Avg Trend Score</div>
            </div>
        </div>
        
        {% for trend in trends %}
        <div class="trend-card">
            <div class="trend-rank">#{loop.index}</div>
            <div class="trend-keyword">{{ trend.keyword_obj.keyword|title }}</div>
            <div class="trend-score">Score: {{ trend.trend_score|round(1) }}/100</div>
            
            <div class="trend-stats">
                <div class="stat-item">
                    <div class="stat-value">{{ trend.total_listings or 0 }}</div>
                    <div class="stat-label">Listings</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{{ trend.total_sales or 0 }}</div>
                    <div class="stat-label">Total Sales</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{{ (trend.growth_rate or 0)|round(1) }}%</div>
                    <div class="stat-label">Growth Rate</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">
                        {% if trend.average_price %}
                            ${{ trend.average_price|round(2) }}
                        {% else %}
                            N/A
                        {% endif %}
                    </div>
                    <div class="stat-label">Avg Price</div>
                </div>
            </div>
            
            {% if trend.price_trend %}
            <div style="margin-top: 10px;">
                Price Trend: 
                <span class="price-trend price-{{ trend.price_trend }}">
                    {% if trend.price_trend == 'up' %}📈 Rising
                    {% elif trend.price_trend == 'down' %}📉 Falling
                    {% else %}➡️ Stable{% endif %}
                </span>
            </div>
            {% endif %}
            
            {% if trend.confidence_score %}
            <div style="margin-top: 10px; font-size: 12px; color: #7f8c8d;">
                Confidence: {{ trend.confidence_score|round(1) }}% | 
                Analysis Period: {{ trend.analysis_period_days }} days
            </div>
            {% endif %}
        </div>
        {% endfor %}
        
        <div style="text-align: center; margin-top: 40px;">
            <a href="https://etsy.com/search?q={{ trends[0].keyword_obj.keyword if trends else 'trending' }}" class="cta-button">
                🔍 Explore on Etsy
            </a>
        </div>
    </div>
    
    <div class="footer">
        <p>Generated by Etsy Trend Radar on {{ generation_time }}</p>
        <p>This automated report analyzes Etsy marketplace trends to identify emerging opportunities.</p>
        <p style="font-size: 10px; margin-top: 10px;">
            Data is collected ethically and in compliance with Etsy's Terms of Service.
        </p>
    </div>
</body>
</html>
"""


class EmailService:
    """Service for sending trend reports via email"""
    
    def __init__(self, db: Session):
        self.db = db
        self.templates = Environment(
            loader=TemplateLoader({
                'daily_trends': EmailTemplates.DAILY_TRENDS
            })
        )
        
    @retry_with_backoff(max_retries=3, base_delay=2.0, exceptions=(EmailServiceException,))
    async def send_daily_trends_email(self, trends: List[TrendResponse], 
                                    recipient_email: Optional[str] = None) -> Dict[str, Any]:
        """
        Send daily trends email
        
        Args:
            trends: List of trend data
            recipient_email: Override default recipient
            
        Returns:
            Email campaign result
        """
        try:
            if not trends:
                app_logger.warning("No trends to send in email")
                return {"status": "skipped", "reason": "no_trends"}
                
            # Use provided email or default from settings
            to_email = recipient_email or settings.to_email
            
            # Generate email content
            email_data = self._prepare_email_data(trends)
            subject = f"🔥 Etsy Emerging Trends - {email_data['date_formatted']}"
            
            # Render HTML content
            template = self.templates.get_template('daily_trends')
            html_content = template.render(
                subject=subject,
                trends=trends,
                **email_data
            )
            
            # Create campaign record
            campaign_id = str(uuid.uuid4())
            campaign = EmailCampaign(
                campaign_id=campaign_id,
                subject=subject,
                recipient_email=to_email,
                provider=settings.email_provider,
                status="pending",
                trends_included=[trend.id for trend in trends],
                template_data=email_data
            )
            
            self.db.add(campaign)
            self.db.commit()
            
            # Send email based on provider
            if settings.email_provider == "beehiiv":
                result = await self._send_via_beehiiv(subject, html_content, to_email)
            elif settings.email_provider == "mailerlite":
                result = await self._send_via_mailerlite(subject, html_content, to_email)
            else:
                raise EmailServiceException(f"Unsupported email provider: {settings.email_provider}")
                
            # Update campaign with result
            campaign.status = "sent" if result["success"] else "failed"
            campaign.provider_response = result
            campaign.sent_at = datetime.utcnow() if result["success"] else None
            campaign.error_message = result.get("error") if not result["success"] else None
            
            self.db.commit()
            
            if result["success"]:
                app_logger.info(f"Daily trends email sent successfully to {to_email}")
            else:
                app_logger.error(f"Failed to send daily trends email: {result.get('error')}")
                
            return {
                "campaign_id": campaign_id,
                "status": campaign.status,
                "recipient": to_email,
                "trends_count": len(trends),
                "provider_result": result
            }
            
        except Exception as e:
            app_logger.error(f"Error sending daily trends email: {e}")
            raise EmailServiceException(f"Failed to send email: {e}")
            
    def _prepare_email_data(self, trends: List[TrendResponse]) -> Dict[str, Any]:
        """Prepare data for email template"""
        now = datetime.utcnow()
        
        # Calculate summary statistics
        total_listings = sum(trend.total_listings or 0 for trend in trends)
        prices = [trend.average_price for trend in trends if trend.average_price]
        avg_price = sum(prices) / len(prices) if prices else 0
        
        trend_scores = [trend.trend_score for trend in trends]
        avg_trend_score = sum(trend_scores) / len(trend_scores) if trend_scores else 0
        
        return {
            "date_formatted": now.strftime("%B %d, %Y"),
            "generation_time": now.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "total_listings": total_listings,
            "avg_price": avg_price,
            "avg_trend_score": avg_trend_score
        }
        
    async def _send_via_beehiiv(self, subject: str, html_content: str, 
                              recipient_email: str) -> Dict[str, Any]:
        """Send email via Beehiiv API"""
        try:
            if not settings.beehiiv_api_key or not settings.beehiiv_publication_id:
                raise EmailServiceException("Beehiiv API credentials not configured")
                
            url = f"https://api.beehiiv.com/v2/publications/{settings.beehiiv_publication_id}/posts"
            
            headers = {
                "Authorization": f"Bearer {settings.beehiiv_api_key}",
                "Content-Type": "application/json"
            }
            
            # Beehiiv creates posts, not direct emails
            # You would typically create a post and then send to subscribers
            payload = {
                "title": subject,
                "content_html": html_content,
                "status": "confirmed",
                "send_to_all_free": True,
                "send_to_all_premium": True
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 201:
                        result = await response.json()
                        return {
                            "success": True,
                            "provider": "beehiiv",
                            "response": result
                        }
                    else:
                        error_text = await response.text()
                        return {
                            "success": False,
                            "provider": "beehiiv",
                            "error": f"HTTP {response.status}: {error_text}"
                        }
                        
        except Exception as e:
            app_logger.error(f"Beehiiv API error: {e}")
            return {
                "success": False,
                "provider": "beehiiv",
                "error": str(e)
            }
            
    async def _send_via_mailerlite(self, subject: str, html_content: str, 
                                 recipient_email: str) -> Dict[str, Any]:
        """Send email via MailerLite API"""
        try:
            if not settings.mailerlite_api_key:
                raise EmailServiceException("MailerLite API key not configured")
                
            # MailerLite campaign creation
            url = "https://api.mailerlite.com/api/v2/campaigns"
            
            headers = {
                "X-MailerLite-ApiKey": settings.mailerlite_api_key,
                "Content-Type": "application/json"
            }
            
            payload = {
                "type": "regular",
                "subject": subject,
                "groups": [settings.mailerlite_group_id] if settings.mailerlite_group_id else [],
                "content": {
                    "html": html_content,
                    "plain": self._html_to_text(html_content)
                }
            }
            
            async with aiohttp.ClientSession() as session:
                # Create campaign
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        campaign_data = await response.json()
                        campaign_id = campaign_data["id"]
                        
                        # Send campaign
                        send_url = f"https://api.mailerlite.com/api/v2/campaigns/{campaign_id}/actions/send"
                        async with session.post(send_url, headers=headers) as send_response:
                            if send_response.status == 200:
                                return {
                                    "success": True,
                                    "provider": "mailerlite",
                                    "campaign_id": campaign_id,
                                    "response": await send_response.json()
                                }
                            else:
                                error_text = await send_response.text()
                                return {
                                    "success": False,
                                    "provider": "mailerlite",
                                    "error": f"Send failed HTTP {send_response.status}: {error_text}"
                                }
                    else:
                        error_text = await response.text()
                        return {
                            "success": False,
                            "provider": "mailerlite",
                            "error": f"Campaign creation failed HTTP {response.status}: {error_text}"
                        }
                        
        except Exception as e:
            app_logger.error(f"MailerLite API error: {e}")
            return {
                "success": False,
                "provider": "mailerlite",
                "error": str(e)
            }
            
    def _html_to_text(self, html_content: str) -> str:
        """Convert HTML to plain text for email"""
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_content, 'html.parser')
            return soup.get_text()
        except Exception:
            # Fallback to simple text extraction
            import re
            text = re.sub(r'<[^>]+>', '', html_content)
            return ' '.join(text.split())
            
    async def send_test_email(self, recipient_email: str) -> Dict[str, Any]:
        """Send a test email with sample data"""
        try:
            # Create sample trend data
            from src.models.models import Keyword
            
            sample_keyword = Keyword(id=1, keyword="handmade jewelry")
            sample_trends = [
                TrendResponse(
                    id=1,
                    keyword_id=1,
                    keyword_obj=sample_keyword,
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
            
            result = await self.send_daily_trends_email(sample_trends, recipient_email)
            
            app_logger.info(f"Test email sent to {recipient_email}")
            return result
            
        except Exception as e:
            app_logger.error(f"Error sending test email: {e}")
            raise EmailServiceException(f"Failed to send test email: {e}")
            
    def get_email_campaigns(self, days: int = 30, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent email campaigns"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            campaigns = self.db.query(EmailCampaign).filter(
                EmailCampaign.created_at >= cutoff_date
            ).order_by(EmailCampaign.created_at.desc()).limit(limit).all()
            
            return [
                {
                    "campaign_id": campaign.campaign_id,
                    "subject": campaign.subject,
                    "recipient_email": campaign.recipient_email,
                    "provider": campaign.provider,
                    "status": campaign.status,
                    "trends_count": len(campaign.trends_included or []),
                    "sent_at": campaign.sent_at.isoformat() if campaign.sent_at else None,
                    "created_at": campaign.created_at.isoformat(),
                    "error_message": campaign.error_message
                }
                for campaign in campaigns
            ]
            
        except Exception as e:
            app_logger.error(f"Error getting email campaigns: {e}")
            raise EmailServiceException(f"Failed to get email campaigns: {e}")