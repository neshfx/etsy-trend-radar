# Etsy Trend Radar 🔥

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688.svg)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A comprehensive backend system for automatically detecting emerging Etsy product trends through intelligent scraping, statistical analysis, and automated email reporting.

## 🚀 Features

### Core Functionality
- **Intelligent Web Scraping**: Advanced Playwright-based scraper with rate limiting and anti-detection measures
- **Statistical Trend Analysis**: Multi-dimensional trend scoring using velocity, popularity, growth rate, and confidence metrics
- **Automated Email Reports**: Beautiful HTML newsletters sent via Beehiiv or MailerLite
- **Scheduled Operations**: Configurable cron-based automation for scraping, analysis, and reporting
- **Comprehensive API**: RESTful API with full CRUD operations and advanced analytics endpoints

### Advanced Features
- **5-Table Database Schema**: Optimized for analytics with keywords, listings, trends, sessions, and campaigns
- **Rate Limiting & Error Recovery**: Robust scraping with exponential backoff and retry mechanisms
- **Real-time Health Monitoring**: Comprehensive health checks and system diagnostics
- **Docker Deployment**: Production-ready containerization with multi-stage builds
- **Extensive Testing**: Unit, integration, and API tests with mocking for external services

## 📋 Requirements

- Python 3.11+
- Docker & Docker Compose (recommended)
- Beehiiv or MailerLite API credentials
- 4GB RAM minimum (for Playwright browser)

## 🛠️ Installation

### Option 1: Docker Deployment (Recommended)

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd etsy-trend-radar
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and configuration
   ```

3. **Deploy with Docker:**
   ```bash
   # Quick deployment
   ./scripts/deploy.sh

   # Or manually
   docker-compose up -d
   ```

4. **Verify deployment:**
   ```bash
   curl http://localhost:8000/health
   ```

### Option 2: Local Development

1. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

3. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env file with your configuration
   ```

4. **Run the application:**
   ```bash
   python main.py
   ```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with the following configuration:

```bash
# Database Configuration
DATABASE_URL=sqlite:///./etsy_trends.db

# Scraping Configuration
ETSY_BASE_URL=https://www.etsy.com/search
SCRAPING_DELAY_MIN=2
SCRAPING_DELAY_MAX=5
MAX_PAGES_PER_KEYWORD=3

# Email Service Configuration (Choose one)
# Beehiiv
BEEHIIV_API_KEY=your_beehiiv_api_key
BEEHIIV_PUBLICATION_ID=your_publication_id

# MailerLite
MAILERLITE_API_KEY=your_mailerlite_api_key
MAILERLITE_GROUP_ID=your_group_id

EMAIL_PROVIDER=beehiiv
FROM_EMAIL=trends@yourdomain.com
TO_EMAIL=your-email@example.com

# Scheduling (Cron format)
SCRAPING_SCHEDULE=0 7 * * *    # Daily at 7:00 AM UTC
ANALYSIS_SCHEDULE=30 7 * * *   # Daily at 7:30 AM UTC
EMAIL_SCHEDULE=0 8 * * *       # Daily at 8:00 AM UTC

# API Configuration
API_SECRET_KEY=your-super-secret-key
DEBUG=false

# Default Keywords (comma-separated)
DEFAULT_KEYWORDS=handmade jewelry,vintage clothing,home decor,custom gifts,art prints
```

### Email Provider Setup

#### Beehiiv Setup
1. Sign up for [Beehiiv](https://beehiiv.com)
2. Create a publication
3. Get your API key and publication ID from settings
4. Set `EMAIL_PROVIDER=beehiiv` in your `.env` file

#### MailerLite Setup
1. Sign up for [MailerLite](https://mailerlite.com)
2. Get your API key from integrations
3. Create a subscriber group and note the group ID
4. Set `EMAIL_PROVIDER=mailerlite` in your `.env` file

## 🔧 Usage

### API Documentation

Once running, visit:
- **Interactive API Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

### Key API Endpoints

#### Keywords Management
```bash
# Get all keywords
GET /api/v1/keywords/

# Create new keyword
POST /api/v1/keywords/
{
  "keyword": "handmade jewelry",
  "is_active": true,
  "priority": 1
}

# Get keyword statistics
GET /api/v1/keywords/{id}/statistics?days=30
```

#### Trend Analysis
```bash
# Get top trends
GET /api/v1/trends/?limit=10

# Trigger trend analysis
POST /api/v1/trends/analyze

# Get trend insights
GET /api/v1/trends/insights?days=7
```

#### Scraping Operations
```bash
# Trigger manual scraping
POST /api/v1/scraping/trigger

# Get scraping status
GET /api/v1/scraping/status

# Get recent listings
GET /api/v1/scraping/listings?days=7
```

#### Email Campaigns
```bash
# Send trends email
POST /api/v1/email/send-trends

# Send test email
POST /api/v1/email/send-test?recipient_email=test@example.com

# Get campaign history
GET /api/v1/email/campaigns
```

#### Scheduler Management
```bash
# Get scheduler status
GET /api/v1/scheduler/status

# Run full pipeline manually
POST /api/v1/scheduler/pipeline/run

# Pause a job
POST /api/v1/scheduler/jobs/{job_id}/pause
```

### Command Line Scripts

#### Deployment
```bash
# Deploy application
./scripts/deploy.sh

# Stop services
./scripts/deploy.sh stop

# View logs
./scripts/deploy.sh logs

# Clean up
./scripts/deploy.sh clean
```

#### Testing
```bash
# Run all tests
./scripts/run-tests.sh

# Run with coverage
./scripts/run-tests.sh coverage

# Run specific tests
./scripts/run-tests.sh specific test_keyword

# Run in Docker
./scripts/run-tests.sh docker
```

## 🏗️ Architecture

### System Overview
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Scheduler     │───▶│   Scraper       │───▶│   Database      │
│   (APScheduler) │    │   (Playwright)  │    │   (SQLite)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Analyzer      │───▶│   Email Service │───▶│   External APIs │
│   (Statistical) │    │   (Templates)   │    │   (Beehiiv/ML)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │
         ▼                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI REST API                           │
│              (Health, Keywords, Trends, etc.)                  │
└─────────────────────────────────────────────────────────────────┘
```

### Database Schema
- **keywords**: Search terms and their configuration
- **listings**: Scraped product data from Etsy
- **trends**: Calculated trend metrics and scores
- **scraping_sessions**: Tracking and debugging scraping runs
- **email_campaigns**: Email delivery tracking and history

### Core Components

#### 1. Scraping Engine (`src/services/scraper.py`)
- Playwright-based web scraping with stealth techniques
- Rate limiting and random delays
- Error recovery with exponential backoff
- User agent rotation and anti-detection measures

#### 2. Trend Analyzer (`src/core/trend_analyzer.py`)
- Multi-dimensional scoring algorithm
- Statistical confidence calculation
- Growth rate and velocity analysis
- Price trend detection

#### 3. Email Service (`src/services/email_service.py`)
- Beautiful HTML email templates
- Multi-provider support (Beehiiv, MailerLite)
- Template rendering with Jinja2
- Campaign tracking and analytics

#### 4. Scheduler (`src/jobs/scheduler.py`)
- APScheduler-based job management
- Configurable cron scheduling
- Job monitoring and health checks
- Manual job triggering

## 🧪 Testing

### Running Tests

The project includes comprehensive test coverage:

```bash
# Run all tests locally
pytest

# Run with coverage report
pytest --cov=src --cov-report=html

# Run specific test categories
pytest -m unit          # Unit tests only
pytest -m integration   # Integration tests only
pytest -k "test_trend"  # Tests matching pattern
```

### Test Structure
- `src/tests/test_models.py` - Database model tests
- `src/tests/test_keyword_manager.py` - Keyword management tests
- `src/tests/test_trend_analyzer.py` - Trend analysis tests
- `src/tests/test_email_service.py` - Email service tests
- `src/tests/test_api_endpoints.py` - API endpoint tests

### Mocking External Services
Tests include mocks for:
- Playwright browser automation
- Email service APIs (Beehiiv, MailerLite)
- External web requests

## 🐳 Docker Deployment

### Production Deployment
```bash
# Standard deployment
docker-compose up -d

# With PostgreSQL
docker-compose --profile with-postgres up -d

# With Nginx reverse proxy
docker-compose --profile with-nginx up -d

# With Redis caching
docker-compose --profile with-redis up -d
```

### Development Environment
```bash
# Development with hot reload
docker-compose -f docker-compose.dev.yml up -d

# Run tests in Docker
docker-compose -f docker-compose.dev.yml --profile testing run test-runner
```

### Multi-stage Build
The Dockerfile uses multi-stage builds for optimization:
- **Base**: Common dependencies and system setup
- **Development**: Full development environment with test tools
- **Production**: Minimal production image with only runtime dependencies

## 📊 Monitoring & Analytics

### Health Checks
- Database connectivity monitoring
- Scheduler status tracking
- External service availability
- System resource monitoring

### Logging
- Structured logging with Loguru
- Configurable log levels
- File rotation and compression
- Correlation IDs for request tracing

### Metrics & Analytics
- Scraping success rates
- Trend analysis performance
- Email delivery statistics
- API endpoint usage

## 🔒 Security Considerations

### Data Protection
- No sensitive data logged
- API key encryption in environment variables
- User agent rotation for scraping anonymity
- Rate limiting to prevent abuse

### Compliance
- Respects robots.txt (where applicable)
- Implements reasonable delays between requests
- Provides clear attribution in email footers
- Includes Terms of Service compliance notices

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guidelines
- Add tests for new functionality
- Update documentation for API changes
- Use type hints throughout the codebase

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙋‍♂️ Support

### Troubleshooting

#### Common Issues

1. **Playwright Browser Installation**
   ```bash
   playwright install chromium
   playwright install-deps chromium
   ```

2. **Database Migration Issues**
   ```bash
   # Delete database and restart
   rm etsy_trends.db
   python main.py
   ```

3. **Email Service Configuration**
   - Verify API keys are correct
   - Check provider-specific settings
   - Test with `/api/v1/email/send-test` endpoint

4. **Docker Permission Issues**
   ```bash
   # Fix ownership issues
   sudo chown -R $USER:$USER data/ logs/
   ```

### Getting Help

- Check the [API documentation](http://localhost:8000/docs) for endpoint details
- Review logs at `logs/etsy_trends.log`
- Use health check endpoints for diagnostics
- Open an issue on GitHub for bug reports

## 🗺️ Roadmap

### Planned Features
- [ ] Social media trend correlation
- [ ] Advanced price prediction models
- [ ] Multi-marketplace support (Amazon, eBay)
- [ ] Real-time trend alerts
- [ ] Interactive dashboard UI
- [ ] Machine learning trend classification
- [ ] API rate limiting and authentication
- [ ] Kubernetes deployment manifests

### Performance Improvements
- [ ] Redis caching layer
- [ ] PostgreSQL optimization
- [ ] Async scraping improvements
- [ ] GraphQL API option

---

**Built with ❤️ for the maker community**

*Etsy Trend Radar helps creators and entrepreneurs identify emerging market opportunities through data-driven insights.*