import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoints:
    """Test health check endpoints"""
    
    def test_health_check(self, client):
        """Test basic health check"""
        response = client.get("/api/v1/health/")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] in ["healthy", "unhealthy"]
        assert "timestamp" in data
        assert "database" in data
        
    def test_detailed_health_check(self, client):
        """Test detailed health check"""
        response = client.get("/api/v1/health/detailed")
        assert response.status_code == 200
        
        data = response.json()
        assert "database" in data
        assert "services" in data
        assert "configuration" in data


class TestKeywordEndpoints:
    """Test keyword management endpoints"""
    
    def test_get_keywords_empty(self, client):
        """Test getting keywords when none exist"""
        response = client.get("/api/v1/keywords/")
        assert response.status_code == 200
        assert response.json() == []
        
    def test_create_keyword(self, client):
        """Test creating a new keyword"""
        keyword_data = {
            "keyword": "test api keyword",
            "is_active": True,
            "priority": 1
        }
        
        response = client.post("/api/v1/keywords/", json=keyword_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["keyword"] == "test api keyword"
        assert data["is_active"] is True
        assert data["priority"] == 1
        assert "id" in data
        
    def test_create_duplicate_keyword(self, client):
        """Test creating duplicate keyword returns error"""
        keyword_data = {
            "keyword": "duplicate keyword",
            "is_active": True,
            "priority": 1
        }
        
        # Create first keyword
        response1 = client.post("/api/v1/keywords/", json=keyword_data)
        assert response1.status_code == 200
        
        # Try to create duplicate
        response2 = client.post("/api/v1/keywords/", json=keyword_data)
        assert response2.status_code == 409
        assert "already exists" in response2.json()["detail"]
        
    def test_get_keyword_by_id(self, client):
        """Test getting a keyword by ID"""
        # Create keyword first
        keyword_data = {
            "keyword": "get by id test",
            "is_active": True,
            "priority": 1
        }
        create_response = client.post("/api/v1/keywords/", json=keyword_data)
        keyword_id = create_response.json()["id"]
        
        # Get keyword by ID
        response = client.get(f"/api/v1/keywords/{keyword_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == keyword_id
        assert data["keyword"] == "get by id test"
        
    def test_get_nonexistent_keyword(self, client):
        """Test getting non-existent keyword returns 404"""
        response = client.get("/api/v1/keywords/99999")
        assert response.status_code == 404
        
    def test_update_keyword(self, client):
        """Test updating a keyword"""
        # Create keyword first
        keyword_data = {
            "keyword": "update test",
            "is_active": True,
            "priority": 1
        }
        create_response = client.post("/api/v1/keywords/", json=keyword_data)
        keyword_id = create_response.json()["id"]
        
        # Update keyword
        update_data = {
            "keyword": "updated keyword",
            "is_active": False,
            "priority": 2
        }
        response = client.put(f"/api/v1/keywords/{keyword_id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["keyword"] == "updated keyword"
        assert data["is_active"] is False
        assert data["priority"] == 2
        
    def test_delete_keyword(self, client):
        """Test deleting a keyword"""
        # Create keyword first
        keyword_data = {
            "keyword": "delete test",
            "is_active": True,
            "priority": 1
        }
        create_response = client.post("/api/v1/keywords/", json=keyword_data)
        keyword_id = create_response.json()["id"]
        
        # Delete keyword
        response = client.delete(f"/api/v1/keywords/{keyword_id}")
        assert response.status_code == 200
        assert "deleted successfully" in response.json()["message"]
        
        # Verify keyword is deleted
        get_response = client.get(f"/api/v1/keywords/{keyword_id}")
        assert get_response.status_code == 404
        
    def test_toggle_keyword_status(self, client):
        """Test toggling keyword status"""
        # Create keyword first
        keyword_data = {
            "keyword": "toggle test",
            "is_active": True,
            "priority": 1
        }
        create_response = client.post("/api/v1/keywords/", json=keyword_data)
        keyword_id = create_response.json()["id"]
        
        # Toggle status
        response = client.post(f"/api/v1/keywords/{keyword_id}/toggle")
        assert response.status_code == 200
        
        data = response.json()
        assert data["is_active"] is False  # Should be toggled from True to False
        
    def test_initialize_default_keywords(self, client):
        """Test initializing default keywords"""
        response = client.post("/api/v1/keywords/initialize")
        assert response.status_code == 200
        
        data = response.json()
        assert "keywords_created" in data
        assert "keywords" in data


class TestTrendEndpoints:
    """Test trend analysis endpoints"""
    
    def test_get_top_trends_empty(self, client):
        """Test getting trends when none exist"""
        response = client.get("/api/v1/trends/")
        assert response.status_code == 200
        assert response.json() == []
        
    def test_analyze_trends(self, client):
        """Test triggering trend analysis"""
        response = client.post("/api/v1/trends/analyze")
        assert response.status_code == 200
        
        data = response.json()
        assert "trends_analyzed" in data
        assert "analysis_period_days" in data
        
    def test_trends_summary(self, client):
        """Test getting trends summary"""
        response = client.get("/api/v1/trends/summary")
        assert response.status_code == 200
        
        data = response.json()
        assert "summary_statistics" in data
        assert "top_performers" in data
        
    def test_trends_leaderboard(self, client):
        """Test getting trends leaderboard"""
        response = client.get("/api/v1/trends/leaderboard")
        assert response.status_code == 200
        
        data = response.json()
        assert "metric" in data
        assert "leaderboard" in data
        
    def test_trends_insights(self, client):
        """Test getting trend insights"""
        response = client.get("/api/v1/trends/insights")
        assert response.status_code == 200
        
        data = response.json()
        assert "high_growth_opportunities" in data
        assert "fast_moving_trends" in data


class TestScrapingEndpoints:
    """Test scraping endpoints"""
    
    def test_trigger_scraping(self, client):
        """Test triggering scraping job"""
        response = client.post("/api/v1/scraping/trigger")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "started"
        assert "message" in data
        
    def test_get_scraping_status(self, client):
        """Test getting scraping status"""
        response = client.get("/api/v1/scraping/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "summary" in data
        assert "recent_sessions" in data
        
    def test_get_recent_listings(self, client):
        """Test getting recent listings"""
        response = client.get("/api/v1/scraping/listings")
        assert response.status_code == 200
        
        data = response.json()
        assert "listings" in data
        assert "total_listings" in data
        
    def test_get_scraping_statistics(self, client):
        """Test getting scraping statistics"""
        response = client.get("/api/v1/scraping/statistics")
        assert response.status_code == 200
        
        data = response.json()
        assert "listing_statistics" in data
        assert "session_statistics" in data


class TestEmailEndpoints:
    """Test email service endpoints"""
    
    def test_send_trends_email(self, client):
        """Test sending trends email"""
        response = client.post("/api/v1/email/send-trends")
        assert response.status_code == 200
        
        data = response.json()
        # Should skip if no trends available
        assert data["status"] in ["scheduled", "skipped"]
        
    def test_get_email_campaigns(self, client):
        """Test getting email campaigns"""
        response = client.get("/api/v1/email/campaigns")
        assert response.status_code == 200
        
        data = response.json()
        assert "summary" in data
        assert "campaigns" in data
        
    def test_email_config(self, client):
        """Test getting email configuration"""
        response = client.get("/api/v1/email/config")
        assert response.status_code == 200
        
        data = response.json()
        assert "email_provider" in data
        assert "provider_configured" in data
        
    def test_email_statistics(self, client):
        """Test getting email statistics"""
        response = client.get("/api/v1/email/statistics")
        assert response.status_code == 200
        
        data = response.json()
        assert "summary" in data
        assert "daily_activity" in data


class TestSchedulerEndpoints:
    """Test scheduler management endpoints"""
    
    def test_scheduler_status(self, client):
        """Test getting scheduler status"""
        response = client.get("/api/v1/scheduler/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "running" in data
        assert "jobs" in data
        
    def test_run_full_pipeline(self, client):
        """Test running full pipeline"""
        response = client.post("/api/v1/scheduler/pipeline/run")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "started"
        assert "steps" in data