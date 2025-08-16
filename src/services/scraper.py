import asyncio
import random
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from urllib.parse import urlencode
from playwright.async_api import async_playwright, Browser, Page
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from src.config.settings import settings
from src.utils.logger import app_logger
from src.utils.retry import retry_with_backoff, rate_limit_retry
from src.utils.exceptions import ScrapingException, RateLimitException
from src.models.database import get_db
from src.models.models import Listing, ScrapingSession, Keyword


class EtsyScraper:
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.user_agents = settings.get_user_agents_list()
        
    async def __aenter__(self):
        await self.start_browser()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close_browser()
        
    async def start_browser(self):
        """Initialize Playwright browser with stealth settings"""
        try:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=True,
                args=[
                    '--no-sandbox',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--disable-extensions',
                    '--disable-gpu',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor'
                ]
            )
            app_logger.info("Browser started successfully")
        except Exception as e:
            app_logger.error(f"Failed to start browser: {e}")
            raise ScrapingException(f"Browser initialization failed: {e}")
            
    async def close_browser(self):
        """Close the browser"""
        if self.browser:
            await self.browser.close()
            app_logger.info("Browser closed")
            
    async def create_page(self) -> Page:
        """Create a new page with random user agent and stealth settings"""
        if not self.browser:
            raise ScrapingException("Browser not initialized")
            
        page = await self.browser.new_page()
        
        # Set random user agent
        user_agent = random.choice(self.user_agents)
        await page.set_user_agent(user_agent)
        
        # Set viewport
        await page.set_viewport_size({"width": 1366, "height": 768})
        
        # Add stealth scripts
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
        """)
        
        return page
        
    @retry_with_backoff(max_retries=3, base_delay=2.0, exceptions=(ScrapingException, RateLimitException))
    async def scrape_etsy_search(self, keyword: str, max_pages: int = None) -> List[Dict[str, Any]]:
        """
        Scrape Etsy search results for a given keyword
        
        Args:
            keyword: Search term
            max_pages: Maximum pages to scrape (defaults to settings)
            
        Returns:
            List of listing dictionaries
        """
        if max_pages is None:
            max_pages = settings.max_pages_per_keyword
            
        all_listings = []
        
        try:
            page = await self.create_page()
            
            for page_num in range(1, max_pages + 1):
                app_logger.info(f"Scraping page {page_num} for keyword: {keyword}")
                
                # Build search URL
                search_params = {
                    'q': keyword,
                    'page': page_num,
                    'ref': 'pagination'
                }
                search_url = f"{settings.etsy_base_url}?{urlencode(search_params)}"
                
                # Navigate to page with timeout
                try:
                    await page.goto(search_url, wait_until='networkidle', timeout=30000)
                except Exception as e:
                    app_logger.warning(f"Navigation timeout for {search_url}: {e}")
                    await page.wait_for_load_state('domcontentloaded')
                
                # Check for rate limiting or blocking
                await self._check_for_blocking(page)
                
                # Extract listings from current page
                page_listings = await self._extract_listings_from_page(page, keyword, page_num)
                all_listings.extend(page_listings)
                
                app_logger.info(f"Found {len(page_listings)} listings on page {page_num}")
                
                # Random delay between pages
                delay = random.uniform(settings.scraping_delay_min, settings.scraping_delay_max)
                await asyncio.sleep(delay)
                
            await page.close()
            
        except Exception as e:
            app_logger.error(f"Error scraping keyword '{keyword}': {e}")
            raise ScrapingException(f"Failed to scrape keyword '{keyword}': {e}")
            
        app_logger.info(f"Completed scraping for '{keyword}': {len(all_listings)} total listings")
        return all_listings
        
    async def _check_for_blocking(self, page: Page):
        """Check if we're being blocked or rate limited"""
        try:
            # Check for common blocking indicators
            content = await page.content()
            
            blocking_indicators = [
                "blocked",
                "captcha",
                "unusual traffic",
                "temporarily unavailable",
                "rate limit",
                "access denied"
            ]
            
            content_lower = content.lower()
            for indicator in blocking_indicators:
                if indicator in content_lower:
                    app_logger.warning(f"Potential blocking detected: {indicator}")
                    raise RateLimitException(f"Detected blocking indicator: {indicator}")
                    
            # Check if we got redirected to an error page
            current_url = page.url
            if "error" in current_url.lower() or "blocked" in current_url.lower():
                raise RateLimitException(f"Redirected to error page: {current_url}")
                
        except RateLimitException:
            raise
        except Exception as e:
            app_logger.warning(f"Error checking for blocking: {e}")
            
    async def _extract_listings_from_page(self, page: Page, keyword: str, page_num: int) -> List[Dict[str, Any]]:
        """Extract listing data from current page"""
        listings = []
        
        try:
            # Wait for search results to load
            await page.wait_for_selector('[data-test-id="search-results"]', timeout=10000)
            
            # Get page content
            content = await page.content()
            soup = BeautifulSoup(content, 'html.parser')
            
            # Find listing elements (Etsy's structure may change, so we use multiple selectors)
            listing_selectors = [
                '[data-test-id="listing-card"]',
                '.listing-card',
                '.v2-listing-card',
                '.shop2-listing-card'
            ]
            
            listing_elements = []
            for selector in listing_selectors:
                elements = soup.select(selector)
                if elements:
                    listing_elements = elements
                    break
                    
            if not listing_elements:
                app_logger.warning(f"No listing elements found on page {page_num} for keyword: {keyword}")
                return listings
                
            for idx, element in enumerate(listing_elements, 1):
                try:
                    listing_data = self._extract_listing_data(element, keyword, page_num, idx)
                    if listing_data:
                        listings.append(listing_data)
                except Exception as e:
                    app_logger.warning(f"Error extracting listing {idx}: {e}")
                    continue
                    
        except Exception as e:
            app_logger.error(f"Error extracting listings from page: {e}")
            
        return listings
        
    def _extract_listing_data(self, element, keyword: str, page_num: int, rank: int) -> Optional[Dict[str, Any]]:
        """Extract data from a single listing element"""
        try:
            # Title
            title_selectors = [
                'h3[data-test-id="listing-card-title"] a',
                '.listing-card-title a',
                'h3 a',
                '.v2-listing-card__title'
            ]
            title = self._extract_text_by_selectors(element, title_selectors)
            
            # URL
            url_selectors = [
                'h3[data-test-id="listing-card-title"] a',
                '.listing-card-title a',
                'h3 a'
            ]
            url = self._extract_attribute_by_selectors(element, url_selectors, 'href')
            if url and not url.startswith('http'):
                url = f"https://www.etsy.com{url}"
                
            # Price
            price_selectors = [
                '[data-test-id="listing-card-price"]',
                '.currency-value',
                '.listing-card-price'
            ]
            price_text = self._extract_text_by_selectors(element, price_selectors)
            price = self._parse_price(price_text)
            
            # Shop name
            shop_selectors = [
                '[data-test-id="listing-card-shop-name"]',
                '.shop2-listing-card-shop',
                '.listing-card-shop'
            ]
            shop_name = self._extract_text_by_selectors(element, shop_selectors)
            
            # Sales count
            sales_selectors = [
                '[data-test-id="listing-card-sales"]',
                '.favorite-count',
                '.sales-count'
            ]
            sales_text = self._extract_text_by_selectors(element, sales_selectors)
            sales_count = self._parse_sales_count(sales_text)
            
            # Image URL
            img_selectors = [
                'img[data-test-id="listing-card-image"]',
                '.listing-card-image img',
                'img'
            ]
            image_url = self._extract_attribute_by_selectors(element, img_selectors, 'src')
            
            # Tags (if available in data attributes)
            tags = []
            tags_element = element.find(attrs={'data-tags': True})
            if tags_element:
                tags_data = tags_element.get('data-tags', '')
                if tags_data:
                    tags = [tag.strip() for tag in tags_data.split(',') if tag.strip()]
                    
            # Check if promoted
            is_promoted = bool(element.find(attrs={'data-test-id': 'ad-badge'}))
            
            if not title or not url:
                app_logger.warning(f"Missing required data for listing rank {rank}")
                return None
                
            return {
                'title': title[:500],  # Truncate to fit database
                'price': price,
                'url': url,
                'shop_name': shop_name[:255] if shop_name else None,
                'sales_count': sales_count,
                'tags': tags,
                'listing_rank': (page_num - 1) * 64 + rank,  # Estimate based on page
                'image_url': image_url,
                'is_promoted': is_promoted,
                'keyword': keyword
            }
            
        except Exception as e:
            app_logger.warning(f"Error extracting listing data: {e}")
            return None
            
    def _extract_text_by_selectors(self, element, selectors: List[str]) -> Optional[str]:
        """Extract text using multiple CSS selectors"""
        for selector in selectors:
            found = element.select_one(selector)
            if found and found.get_text(strip=True):
                return found.get_text(strip=True)
        return None
        
    def _extract_attribute_by_selectors(self, element, selectors: List[str], attribute: str) -> Optional[str]:
        """Extract attribute using multiple CSS selectors"""
        for selector in selectors:
            found = element.select_one(selector)
            if found and found.get(attribute):
                return found.get(attribute)
        return None
        
    def _parse_price(self, price_text: Optional[str]) -> Optional[float]:
        """Parse price from text"""
        if not price_text:
            return None
            
        try:
            # Remove currency symbols and extra whitespace
            import re
            price_clean = re.sub(r'[^\d.,]', '', price_text)
            
            # Handle different decimal separators
            if ',' in price_clean and '.' in price_clean:
                # Assume comma is thousands separator
                price_clean = price_clean.replace(',', '')
            elif ',' in price_clean:
                # Could be decimal separator in some locales
                if price_clean.count(',') == 1 and len(price_clean.split(',')[1]) <= 2:
                    price_clean = price_clean.replace(',', '.')
                    
            return float(price_clean)
            
        except (ValueError, AttributeError):
            app_logger.warning(f"Could not parse price: {price_text}")
            return None
            
    def _parse_sales_count(self, sales_text: Optional[str]) -> Optional[int]:
        """Parse sales count from text"""
        if not sales_text:
            return None
            
        try:
            import re
            # Extract numbers from text like "1,234 sales" or "5k sales"
            numbers = re.findall(r'[\d,]+', sales_text.lower())
            if numbers:
                number_str = numbers[0].replace(',', '')
                
                # Handle k/K multiplier
                if 'k' in sales_text.lower():
                    return int(float(number_str) * 1000)
                else:
                    return int(number_str)
                    
        except (ValueError, AttributeError):
            app_logger.warning(f"Could not parse sales count: {sales_text}")
            
        return None


class ScrapingService:
    """Service for managing scraping operations"""
    
    def __init__(self, db: Session):
        self.db = db
        
    async def scrape_keywords(self, keyword_ids: Optional[List[int]] = None) -> Dict[str, Any]:
        """
        Scrape Etsy for specified keywords or all active keywords
        
        Args:
            keyword_ids: List of keyword IDs to scrape. If None, scrapes all active keywords
            
        Returns:
            Summary of scraping results
        """
        # Get keywords to scrape
        if keyword_ids:
            keywords = self.db.query(Keyword).filter(Keyword.id.in_(keyword_ids)).all()
        else:
            keywords = self.db.query(Keyword).filter(Keyword.is_active == True).all()
            
        if not keywords:
            return {"error": "No keywords found to scrape"}
            
        results = {
            "session_id": str(uuid.uuid4()),
            "keywords_scraped": 0,
            "total_listings": 0,
            "keywords": {},
            "errors": []
        }
        
        async with EtsyScraper() as scraper:
            for keyword in keywords:
                try:
                    app_logger.info(f"Starting scrape for keyword: {keyword.keyword}")
                    
                    # Create scraping session
                    session = ScrapingSession(
                        session_id=f"{results['session_id']}_{keyword.id}",
                        keyword_id=keyword.id,
                        status="running"
                    )
                    self.db.add(session)
                    self.db.commit()
                    
                    # Scrape listings
                    listings_data = await scraper.scrape_etsy_search(keyword.keyword)
                    
                    # Save listings to database
                    saved_count = 0
                    for listing_data in listings_data:
                        listing = Listing(
                            title=listing_data['title'],
                            price=listing_data['price'],
                            url=listing_data['url'],
                            shop_name=listing_data['shop_name'],
                            sales_count=listing_data['sales_count'],
                            tags=listing_data['tags'],
                            keyword_id=keyword.id,
                            scraping_session_id=session.id,
                            listing_rank=listing_data['listing_rank'],
                            image_url=listing_data['image_url'],
                            is_promoted=listing_data['is_promoted']
                        )
                        self.db.add(listing)
                        saved_count += 1
                        
                    # Update session
                    session.status = "completed"
                    session.listings_found = saved_count
                    session.pages_scraped = settings.max_pages_per_keyword
                    session.completed_at = datetime.utcnow()
                    
                    self.db.commit()
                    
                    results["keywords_scraped"] += 1
                    results["total_listings"] += saved_count
                    results["keywords"][keyword.keyword] = {
                        "listings_found": saved_count,
                        "session_id": session.session_id
                    }
                    
                    app_logger.info(f"Completed scraping for '{keyword.keyword}': {saved_count} listings")
                    
                except Exception as e:
                    app_logger.error(f"Error scraping keyword '{keyword.keyword}': {e}")
                    
                    # Update session with error
                    if 'session' in locals():
                        session.status = "failed"
                        session.error_message = str(e)
                        session.completed_at = datetime.utcnow()
                        self.db.commit()
                        
                    results["errors"].append({
                        "keyword": keyword.keyword,
                        "error": str(e)
                    })
                    
        app_logger.info(f"Scraping completed: {results['keywords_scraped']} keywords, {results['total_listings']} total listings")
        return results