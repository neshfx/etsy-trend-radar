# Etsy Trend Radar API Documentation

## Overview

The Etsy Trend Radar API provides comprehensive endpoints for managing keyword tracking, trend analysis, scraping operations, email campaigns, and system monitoring.

**Base URL**: `http://localhost:8000/api/v1`

**Interactive Documentation**: `http://localhost:8000/docs`

## Authentication

Currently, the API does not require authentication for development purposes. In production, you should implement proper API key authentication.

## Response Format

All API responses follow a consistent JSON format:

```json
{
  "data": "...",      // Response data (varies by endpoint)
  "status": "success", // success | error
  "message": "...",    // Optional message
  "timestamp": "2024-01-01T12:00:00Z"
}
```

Error responses include additional fields:
```json
{
  "status": "error",
  "error": "Error description",
  "detail": "Detailed error information",
  "status_code": 400
}
```

## Health Endpoints

### GET /health/
Basic health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "1.0.0",
  "database": "healthy",
  "environment": "production"
}
```

### GET /health/detailed
Comprehensive health check with system information.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "1.0.0",
  "database": {
    "status": "healthy",
    "tables": {
      "keywords": 5,
      "listings": 1250,
      "trends": 35,
      "scraping_sessions": 25,
      "email_campaigns": 10
    }
  },
  "services": {
    "email": {
      "provider": "beehiiv",
      "configured": true
    },
    "scraping": {
      "status": "available"
    }
  }
}
```

### GET /health/dependencies
Check external dependencies and services.

**Response:**
```json
{
  "status": "all_dependencies_available",
  "dependencies": {
    "playwright": {"status": "available", "version": "1.40.0"},
    "data_analysis": {"status": "available", "pandas_version": "2.1.4"},
    "email_services": {"status": "available"}
  }
}
```

## Keyword Management

### GET /keywords/
Get all keywords with optional filtering.

**Query Parameters:**
- `active_only` (boolean): Filter to only active keywords
- `limit` (integer): Maximum number of results

**Response:**
```json
[
  {
    "id": 1,
    "keyword": "handmade jewelry",
    "is_active": true,
    "priority": 1,
    "created_at": "2024-01-01T12:00:00Z",
    "updated_at": "2024-01-01T12:00:00Z"
  }
]
```

### POST /keywords/
Create a new keyword.

**Request Body:**
```json
{
  "keyword": "vintage clothing",
  "is_active": true,
  "priority": 2
}
```

**Response:**
```json
{
  "id": 2,
  "keyword": "vintage clothing",
  "is_active": true,
  "priority": 2,
  "created_at": "2024-01-01T12:00:00Z",
  "updated_at": null
}
```

### GET /keywords/{keyword_id}
Get a specific keyword by ID.

**Response:**
```json
{
  "id": 1,
  "keyword": "handmade jewelry",
  "is_active": true,
  "priority": 1,
  "created_at": "2024-01-01T12:00:00Z",
  "updated_at": null
}
```

### PUT /keywords/{keyword_id}
Update an existing keyword.

**Request Body:**
```json
{
  "keyword": "updated keyword name",
  "is_active": false,
  "priority": 3
}
```

### DELETE /keywords/{keyword_id}
Delete a keyword and all associated data.

**Response:**
```json
{
  "message": "Keyword deleted successfully"
}
```

### POST /keywords/{keyword_id}/toggle
Toggle the active status of a keyword.

**Response:**
```json
{
  "id": 1,
  "keyword": "handmade jewelry",
  "is_active": false,
  "priority": 1,
  "created_at": "2024-01-01T12:00:00Z",
  "updated_at": "2024-01-01T12:05:00Z"
}
```

### GET /keywords/{keyword_id}/statistics
Get comprehensive statistics for a keyword.

**Query Parameters:**
- `days` (integer, 1-365): Number of days to analyze (default: 30)

**Response:**
```json
{
  "keyword": "handmade jewelry",
  "keyword_id": 1,
  "period_days": 30,
  "total_listings": 156,
  "price_statistics": {
    "average": 45.99,
    "minimum": 12.50,
    "maximum": 120.00
  },
  "sales_statistics": {
    "average_sales_per_listing": 8.5,
    "total_sales": 1326
  },
  "recent_trends": [
    {
      "trend_score": 85.5,
      "confidence_score": 78.2,
      "date_calculated": "2024-01-01T12:00:00Z"
    }
  ],
  "top_shops": [
    {
      "shop_name": "JewelryMaker123",
      "listing_count": 25,
      "average_price": 52.30
    }
  ]
}
```

### POST /keywords/initialize
Initialize default keywords from configuration.

**Response:**
```json
{
  "message": "Default keywords initialized",
  "keywords_created": 5,
  "keywords": [...]
}
```

### POST /keywords/bulk-priority
Update priorities for multiple keywords.

**Request Body:**
```json
{
  "1": 3,
  "2": 1,
  "3": 2
}
```

**Response:**
```json
{
  "message": "Priorities updated successfully",
  "keywords_updated": 3,
  "keywords": [...]
}
```

## Trend Analysis

### GET /trends/
Get top trending keywords.

**Query Parameters:**
- `limit` (integer, 1-50): Number of top trends to return (default: 10)
- `days` (integer, 1-30): Days back to look for trends (default: 1)

**Response:**
```json
[
  {
    "id": 1,
    "keyword_id": 1,
    "keyword_obj": {
      "id": 1,
      "keyword": "handmade jewelry"
    },
    "trend_score": 85.5,
    "confidence_score": 78.2,
    "velocity_score": 82.1,
    "popularity_score": 89.3,
    "price_trend": "up",
    "average_price": 45.99,
    "total_listings": 156,
    "total_sales": 423,
    "growth_rate": 25.8,
    "analysis_period_days": 7,
    "date_calculated": "2024-01-01T12:00:00Z"
  }
]
```

### POST /trends/analyze
Trigger trend analysis for all active keywords.

**Query Parameters:**
- `analysis_period_days` (integer, 1-30): Number of days to analyze (default: 7)
- `min_listings` (integer, ≥1): Minimum listings required for analysis (default: 5)

**Response:**
```json
{
  "message": "Trend analysis completed",
  "trends_analyzed": 5,
  "analysis_period_days": 7,
  "min_listings_required": 5,
  "top_trends": [...]
}
```

### GET /trends/keyword/{keyword_id}
Get trend history for a specific keyword.

**Query Parameters:**
- `days` (integer, 1-365): Number of days of trend history (default: 30)

**Response:**
```json
{
  "keyword_id": 1,
  "period_days": 30,
  "trend_count": 15,
  "trends": [
    {
      "date": "2024-01-01T12:00:00Z",
      "trend_score": 85.5,
      "confidence_score": 78.2,
      "velocity_score": 82.1,
      "popularity_score": 89.3,
      "growth_rate": 25.8
    }
  ]
}
```

### GET /trends/summary
Get a summary of trending activity.

**Query Parameters:**
- `days` (integer, 1-30): Days to summarize (default: 7)

**Response:**
```json
{
  "period_days": 7,
  "summary_statistics": {
    "total_trend_analyses": 35,
    "average_trend_score": 72.3,
    "highest_trend_score": 94.2,
    "keywords_analyzed": 8
  },
  "top_performers": [
    {
      "keyword": "handmade jewelry",
      "trend_score": 85.5,
      "growth_rate": 25.8,
      "total_listings": 156
    }
  ],
  "price_trend_distribution": {
    "up": 12,
    "down": 5,
    "stable": 18
  }
}
```

### GET /trends/leaderboard
Get a leaderboard of trends by various metrics.

**Query Parameters:**
- `days` (integer, 1-30): Days to look back (default: 7)
- `metric` (string): Metric to rank by (default: "trend_score")
  - Options: `trend_score`, `velocity_score`, `popularity_score`, `growth_rate`, `total_listings`, `total_sales`, `confidence_score`
- `limit` (integer, 1-100): Number of results (default: 20)

**Response:**
```json
{
  "metric": "trend_score",
  "period_days": 7,
  "leaderboard": [
    {
      "rank": 1,
      "keyword": "handmade jewelry",
      "keyword_id": 1,
      "metric_value": 85.5,
      "trend_score": 85.5,
      "confidence_score": 78.2,
      "last_analyzed": "2024-01-01T12:00:00Z"
    }
  ]
}
```

### GET /trends/insights
Get insights and patterns from trend data.

**Query Parameters:**
- `days` (integer, 1-30): Days to analyze (default: 7)

**Response:**
```json
{
  "analysis_period": "7 days",
  "high_growth_opportunities": [
    {
      "keyword": "eco-friendly bags",
      "growth_rate": 45.2,
      "trend_score": 78.9,
      "total_listings": 89
    }
  ],
  "fast_moving_trends": [
    {
      "keyword": "minimalist jewelry",
      "velocity_score": 92.1,
      "trend_score": 83.4
    }
  ],
  "price_trend_insights": [
    {
      "price_trend": "up",
      "average_price": 52.30,
      "trend_count": 12,
      "average_trend_score": 79.5
    }
  ],
  "emerging_keywords": [
    {
      "keyword": "sustainable fashion",
      "trend_score": 76.8,
      "confidence_score": 68.4,
      "keyword_age_days": 3
    }
  ]
}
```

## Scraping Operations

### POST /scraping/trigger
Manually trigger scraping for keywords.

**Query Parameters:**
- `keyword_ids` (array[integer]): Specific keyword IDs to scrape (optional)

**Response:**
```json
{
  "message": "Scraping job started in background",
  "keyword_ids": null,
  "status": "started"
}
```

### GET /scraping/status
Get status of recent scraping sessions.

**Query Parameters:**
- `days` (integer, 1-30): Days back to look for sessions (default: 7)
- `limit` (integer, 1-100): Maximum sessions to return (default: 20)

**Response:**
```json
{
  "period_days": 7,
  "summary": {
    "total_sessions": 25,
    "completed": 23,
    "failed": 1,
    "running": 1,
    "total_listings_scraped": 1250,
    "success_rate": 92.0
  },
  "recent_sessions": [
    {
      "session_id": "session_123_1",
      "keyword": "handmade jewelry",
      "status": "completed",
      "pages_scraped": 3,
      "listings_found": 64,
      "started_at": "2024-01-01T12:00:00Z",
      "completed_at": "2024-01-01T12:05:00Z",
      "duration_minutes": 5.2,
      "error_message": null
    }
  ]
}
```

### GET /scraping/sessions/{session_id}
Get details of a specific scraping session.

**Response:**
```json
{
  "session": {
    "session_id": "session_123_1",
    "keyword": "handmade jewelry",
    "keyword_id": 1,
    "status": "completed",
    "pages_scraped": 3,
    "listings_found": 64,
    "started_at": "2024-01-01T12:00:00Z",
    "completed_at": "2024-01-01T12:05:00Z",
    "error_message": null
  },
  "listings": [
    {
      "id": 1,
      "title": "Beautiful Handmade Silver Ring",
      "price": 45.99,
      "url": "https://etsy.com/listing/123456",
      "shop_name": "JewelryMaker123",
      "sales_count": 25,
      "listing_rank": 1,
      "is_promoted": false,
      "date_scraped": "2024-01-01T12:02:00Z"
    }
  ]
}
```

### GET /scraping/listings
Get recent scraped listings.

**Query Parameters:**
- `keyword_id` (integer): Filter by keyword ID (optional)
- `days` (integer, 1-30): Days back to look (default: 7)
- `limit` (integer, 1-200): Maximum listings to return (default: 50)

**Response:**
```json
{
  "period_days": 7,
  "keyword_id": null,
  "total_listings": 50,
  "listings": [
    {
      "id": 1,
      "title": "Beautiful Handmade Silver Ring",
      "price": 45.99,
      "url": "https://etsy.com/listing/123456",
      "shop_name": "JewelryMaker123",
      "sales_count": 25,
      "keyword": "handmade jewelry",
      "listing_rank": 1,
      "is_promoted": false,
      "date_scraped": "2024-01-01T12:02:00Z"
    }
  ]
}
```

### GET /scraping/statistics
Get comprehensive scraping statistics.

**Query Parameters:**
- `days` (integer, 1-90): Days to analyze (default: 30)

**Response:**
```json
{
  "analysis_period_days": 30,
  "listing_statistics": {
    "total_listings": 1250,
    "keywords_scraped": 8,
    "unique_shops": 245,
    "average_price": 48.75,
    "total_sales": 12450
  },
  "session_statistics": {
    "total_sessions": 45,
    "total_pages_scraped": 135,
    "average_duration_minutes": 4.8
  },
  "keyword_performance": [
    {
      "keyword": "handmade jewelry",
      "total_attempts": 15,
      "successful_attempts": 14,
      "success_rate": 93.3
    }
  ],
  "daily_activity": [
    {
      "date": "2024-01-01",
      "listings_scraped": 64,
      "keywords_active": 3
    }
  ]
}
```

### DELETE /scraping/sessions/{session_id}
Delete a scraping session and associated listings.

**Response:**
```json
{
  "message": "Scraping session deleted successfully",
  "session_id": "session_123_1",
  "listings_deleted": 64
}
```

## Email Campaigns

### POST /email/send-trends
Send daily trends email.

**Query Parameters:**
- `recipient_email` (string): Override recipient email (optional)
- `top_trends_limit` (integer, 1-20): Number of top trends to include (default: 10)

**Response:**
```json
{
  "message": "Trends email scheduled for sending",
  "trends_count": 10,
  "recipient": "user@example.com",
  "status": "scheduled"
}
```

### POST /email/send-test
Send a test email with sample data.

**Query Parameters:**
- `recipient_email` (string, required): Email address to send test to

**Response:**
```json
{
  "message": "Test email sent",
  "recipient": "test@example.com",
  "result": {
    "campaign_id": "test_campaign_123",
    "status": "sent",
    "provider_result": {...}
  }
}
```

### GET /email/campaigns
Get recent email campaigns.

**Query Parameters:**
- `days` (integer, 1-90): Days back to look for campaigns (default: 30)
- `limit` (integer, 1-100): Maximum campaigns to return (default: 50)
- `status` (string): Filter by status (optional)
  - Options: `sent`, `failed`, `pending`

**Response:**
```json
{
  "period_days": 30,
  "summary": {
    "total_campaigns": 15,
    "sent": 13,
    "failed": 1,
    "pending": 1,
    "success_rate": 86.7
  },
  "campaigns": [
    {
      "campaign_id": "campaign_123",
      "subject": "🔥 Etsy Emerging Trends - January 1, 2024",
      "recipient_email": "user@example.com",
      "provider": "beehiiv",
      "status": "sent",
      "trends_count": 10,
      "created_at": "2024-01-01T08:00:00Z",
      "sent_at": "2024-01-01T08:01:00Z",
      "error_message": null
    }
  ]
}
```

### GET /email/campaigns/{campaign_id}
Get details of a specific email campaign.

**Response:**
```json
{
  "campaign": {
    "campaign_id": "campaign_123",
    "subject": "🔥 Etsy Emerging Trends - January 1, 2024",
    "recipient_email": "user@example.com",
    "provider": "beehiiv",
    "status": "sent",
    "created_at": "2024-01-01T08:00:00Z",
    "sent_at": "2024-01-01T08:01:00Z",
    "error_message": null,
    "provider_response": {...},
    "template_data": {...}
  },
  "trends_included": [
    {
      "id": 1,
      "keyword": "handmade jewelry",
      "trend_score": 85.5,
      "date_calculated": "2024-01-01T07:30:00Z"
    }
  ]
}
```

### GET /email/templates/preview
Preview an email template with sample data.

**Query Parameters:**
- `template_name` (string): Template to preview (default: "daily_trends")

**Response:**
```json
{
  "template_name": "daily_trends",
  "subject": "🔥 Etsy Emerging Trends - January 1, 2024",
  "html_content": "<html>...</html>",
  "trends_count": 5,
  "generated_at": "2024-01-01T12:00:00Z"
}
```

### GET /email/config
Get current email service configuration.

**Response:**
```json
{
  "email_provider": "beehiiv",
  "from_email": "trends@example.com",
  "to_email": "user@example.com",
  "provider_configured": true,
  "beehiiv_publication_id": "pub_123"
}
```

### GET /email/statistics
Get email campaign statistics.

**Query Parameters:**
- `days` (integer, 1-90): Days to analyze (default: 30)

**Response:**
```json
{
  "analysis_period_days": 30,
  "summary": {
    "total_campaigns": 15,
    "sent_campaigns": 13,
    "failed_campaigns": 1,
    "pending_campaigns": 1,
    "success_rate": 86.7
  },
  "provider_performance": [
    {
      "provider": "beehiiv",
      "total_campaigns": 15,
      "successful_campaigns": 13,
      "success_rate": 86.7
    }
  ],
  "daily_activity": [
    {
      "date": "2024-01-01",
      "campaigns_created": 1,
      "campaigns_sent": 1
    }
  ]
}
```

## Scheduler Management

### GET /scheduler/status
Get current scheduler status and job information.

**Response:**
```json
{
  "running": true,
  "timezone": "UTC",
  "jobs_count": 4,
  "jobs": [
    {
      "id": "scraping_job",
      "name": "Daily Etsy Scraping",
      "next_run_time": "2024-01-02T07:00:00Z",
      "trigger": "cron[day='*', hour='7', minute='0']",
      "coalesce": true,
      "max_instances": 1
    },
    {
      "id": "analysis_job",
      "name": "Daily Trend Analysis",
      "next_run_time": "2024-01-02T07:30:00Z",
      "trigger": "cron[day='*', hour='7', minute='30']",
      "coalesce": true,
      "max_instances": 1
    },
    {
      "id": "email_job",
      "name": "Daily Email Newsletter",
      "next_run_time": "2024-01-02T08:00:00Z",
      "trigger": "cron[day='*', hour='8', minute='0']",
      "coalesce": true,
      "max_instances": 1
    },
    {
      "id": "health_check_job",
      "name": "System Health Check",
      "next_run_time": "2024-01-01T12:30:00Z",
      "trigger": "cron[minute='*/30']",
      "coalesce": true,
      "max_instances": 1
    }
  ]
}
```

### POST /scheduler/jobs/{job_id}/reschedule
Reschedule a specific job with a new cron expression.

**Request Body:**
```json
{
  "cron_expression": "0 9 * * *"
}
```

**Response:**
```json
{
  "success": true,
  "job_id": "scraping_job",
  "new_schedule": "0 9 * * *",
  "next_run_time": "2024-01-02T09:00:00Z"
}
```

### POST /scheduler/jobs/{job_id}/pause
Pause a specific job.

**Response:**
```json
{
  "success": true,
  "job_id": "scraping_job",
  "status": "paused"
}
```

### POST /scheduler/jobs/{job_id}/resume
Resume a paused job.

**Response:**
```json
{
  "success": true,
  "job_id": "scraping_job",
  "status": "resumed"
}
```

### POST /scheduler/jobs/{job_id}/trigger
Trigger a job to run immediately.

**Response:**
```json
{
  "success": true,
  "job_id": "scraping_job",
  "message": "Job triggered successfully"
}
```

### POST /scheduler/pipeline/run
Run the complete pipeline manually: scraping → analysis → email.

**Response:**
```json
{
  "message": "Full pipeline started in background",
  "steps": ["scraping", "analysis", "email"],
  "status": "started"
}
```

### POST /scheduler/cleanup
Cleanup old data to maintain database size.

**Query Parameters:**
- `days_to_keep` (integer, 7-365): Days of data to keep (default: 30)

**Response:**
```json
{
  "message": "Cleanup task started - will keep 30 days of data",
  "days_to_keep": 30,
  "status": "started"
}
```

## Error Handling

The API uses standard HTTP status codes:

- `200 OK` - Successful request
- `201 Created` - Resource created successfully
- `400 Bad Request` - Invalid request parameters
- `404 Not Found` - Resource not found
- `409 Conflict` - Resource already exists
- `422 Unprocessable Entity` - Validation error
- `500 Internal Server Error` - Server error

Error responses include detailed information:

```json
{
  "detail": "Keyword 'handmade jewelry' already exists",
  "status_code": 409,
  "timestamp": "2024-01-01T12:00:00Z"
}
```

## Rate Limiting

Currently, no rate limiting is implemented. In production, consider implementing:
- Per-IP rate limiting
- API key-based rate limiting
- Different limits for different endpoint categories

## Pagination

For endpoints returning large datasets, pagination may be implemented using:
- `limit` - Number of items per page
- `offset` - Number of items to skip
- `page` - Page number (alternative to offset)

Response includes pagination metadata:
```json
{
  "data": [...],
  "pagination": {
    "total": 1000,
    "page": 1,
    "per_page": 50,
    "pages": 20
  }
}
```

## WebSocket Support

Real-time updates for long-running operations (scraping, analysis) can be implemented using WebSocket connections:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/scraping');
ws.onmessage = function(event) {
  const data = JSON.parse(event.data);
  console.log('Scraping progress:', data);
};
```

---

For more detailed information and interactive testing, visit the auto-generated API documentation at `/docs` when the server is running.