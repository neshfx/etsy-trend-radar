# Etsy Trend Radar Deployment Guide

This guide covers deploying Etsy Trend Radar in various environments, from local development to production cloud deployments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Development](#local-development)
3. [Docker Deployment](#docker-deployment)
4. [Cloud Deployment](#cloud-deployment)
5. [Configuration](#configuration)
6. [Monitoring](#monitoring)
7. [Troubleshooting](#troubleshooting)
8. [Security](#security)

## Prerequisites

### System Requirements

**Minimum:**
- CPU: 2 cores
- RAM: 4GB (for Playwright browser)
- Storage: 10GB
- OS: Ubuntu 20.04+, macOS 10.15+, Windows 10+

**Recommended:**
- CPU: 4 cores
- RAM: 8GB
- Storage: 20GB SSD
- OS: Ubuntu 22.04 LTS

### Software Requirements

- **Docker**: 24.0+ with Docker Compose v2
- **Python**: 3.11+ (for local development)
- **Git**: Latest version
- **curl**: For health checks

### External Services

1. **Email Provider** (choose one):
   - [Beehiiv](https://beehiiv.com) account with API access
   - [MailerLite](https://mailerlite.com) account with API access

2. **Optional Services**:
   - PostgreSQL database (alternative to SQLite)
   - Redis for caching
   - Nginx for reverse proxy

## Local Development

### Quick Start

1. **Clone and setup:**
   ```bash
   git clone <repository-url>
   cd etsy-trend-radar
   cp .env.example .env
   # Edit .env with your configuration
   ```

2. **Using Docker (Recommended):**
   ```bash
   docker-compose -f docker-compose.dev.yml up -d
   ```

3. **Using Python directly:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   playwright install chromium
   python main.py
   ```

4. **Verify installation:**
   ```bash
   curl http://localhost:8000/health
   ```

### Development Features

- **Hot Reload**: Code changes automatically restart the server
- **Debug Mode**: Detailed error messages and stack traces
- **Test Database**: Isolated SQLite database for development
- **Interactive Debugging**: Access to logs and debugging tools

### Running Tests

```bash
# Local tests
./scripts/run-tests.sh

# Docker tests
./scripts/run-tests.sh docker

# With coverage
./scripts/run-tests.sh coverage
```

## Docker Deployment

### Production Deployment

1. **Prepare environment:**
   ```bash
   # Create data directories
   mkdir -p data logs
   
   # Set up environment
   cp .env.example .env
   # Edit .env with production settings
   ```

2. **Deploy with script:**
   ```bash
   chmod +x scripts/deploy.sh
   ./scripts/deploy.sh
   ```

3. **Manual deployment:**
   ```bash
   # Build and start
   docker-compose up -d
   
   # Check status
   docker-compose ps
   docker-compose logs etsy-trends-api
   ```

### Docker Compose Profiles

**Basic deployment:**
```bash
docker-compose up -d
```

**With PostgreSQL:**
```bash
docker-compose --profile with-postgres up -d
```

**With Nginx reverse proxy:**
```bash
docker-compose --profile with-nginx up -d
```

**With Redis caching:**
```bash
docker-compose --profile with-redis up -d
```

**Full stack:**
```bash
docker-compose --profile with-postgres --profile with-nginx --profile with-redis up -d
```

### Docker Management

```bash
# View logs
docker-compose logs -f etsy-trends-api

# Restart services
docker-compose restart

# Update application
git pull
docker-compose build etsy-trends-api
docker-compose up -d etsy-trends-api

# Stop services
docker-compose down

# Clean up
./scripts/deploy.sh clean
```

## Cloud Deployment

### AWS Deployment

#### EC2 Instance

1. **Launch EC2 instance:**
   - AMI: Ubuntu 22.04 LTS
   - Instance type: t3.medium (minimum)
   - Security group: Allow ports 22, 80, 443, 8000
   - Storage: 20GB GP3

2. **Setup instance:**
   ```bash
   # Connect to instance
   ssh -i your-key.pem ubuntu@your-ec2-ip
   
   # Install Docker
   sudo apt update
   sudo apt install -y docker.io docker-compose-v2
   sudo usermod -aG docker ubuntu
   newgrp docker
   
   # Deploy application
   git clone <your-repo>
   cd etsy-trend-radar
   cp .env.example .env
   # Configure .env
   ./scripts/deploy.sh
   ```

3. **Configure domain (optional):**
   ```bash
   # Install certbot for SSL
   sudo apt install -y certbot
   
   # Get SSL certificate
   sudo certbot certonly --standalone -d yourdomain.com
   
   # Update nginx configuration
   # Use docker/nginx.conf as template
   ```

#### ECS Deployment

1. **Create task definition:**
   ```json
   {
     "family": "etsy-trends-radar",
     "networkMode": "awsvpc",
     "requiresCompatibilities": ["FARGATE"],
     "cpu": "1024",
     "memory": "2048",
     "containerDefinitions": [
       {
         "name": "etsy-trends-api",
         "image": "your-account.dkr.ecr.region.amazonaws.com/etsy-trends-radar:latest",
         "portMappings": [
           {
             "containerPort": 8000,
             "protocol": "tcp"
           }
         ],
         "environment": [
           {"name": "DATABASE_URL", "value": "sqlite:///./data/etsy_trends.db"},
           {"name": "DEBUG", "value": "false"}
         ],
         "logConfiguration": {
           "logDriver": "awslogs",
           "options": {
             "awslogs-group": "/ecs/etsy-trends-radar",
             "awslogs-region": "us-east-1",
             "awslogs-stream-prefix": "ecs"
           }
         }
       }
     ]
   }
   ```

2. **Create service:**
   ```bash
   aws ecs create-service \
     --cluster your-cluster \
     --service-name etsy-trends-radar \
     --task-definition etsy-trends-radar:1 \
     --desired-count 1 \
     --launch-type FARGATE \
     --network-configuration "awsvpcConfiguration={subnets=[subnet-12345],securityGroups=[sg-12345],assignPublicIp=ENABLED}"
   ```

### Google Cloud Platform

#### Cloud Run

1. **Build and push image:**
   ```bash
   # Configure gcloud
   gcloud auth configure-docker
   
   # Build and tag
   docker build -t gcr.io/your-project/etsy-trends-radar .
   docker push gcr.io/your-project/etsy-trends-radar
   ```

2. **Deploy to Cloud Run:**
   ```bash
   gcloud run deploy etsy-trends-radar \
     --image gcr.io/your-project/etsy-trends-radar \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated \
     --memory 2Gi \
     --cpu 1 \
     --port 8000 \
     --set-env-vars="DATABASE_URL=sqlite:///./data/etsy_trends.db,DEBUG=false"
   ```

#### Compute Engine

Similar to EC2 deployment but using GCP-specific services:
- Use Google Cloud SQL for PostgreSQL
- Use Cloud Storage for file storage
- Use Cloud Load Balancing for scaling

### DigitalOcean Droplet

1. **Create droplet:**
   - Image: Ubuntu 22.04
   - Size: 4GB RAM minimum
   - Enable monitoring and backups

2. **Deploy:**
   ```bash
   # Follow similar steps as EC2
   ssh root@your-droplet-ip
   apt update && apt install -y docker.io docker-compose-v2
   # Continue with standard deployment
   ```

### Kubernetes Deployment

1. **Create namespace:**
   ```yaml
   apiVersion: v1
   kind: Namespace
   metadata:
     name: etsy-trends
   ```

2. **Create deployment:**
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: etsy-trends-api
     namespace: etsy-trends
   spec:
     replicas: 2
     selector:
       matchLabels:
         app: etsy-trends-api
     template:
       metadata:
         labels:
           app: etsy-trends-api
       spec:
         containers:
         - name: api
           image: etsy-trends-radar:latest
           ports:
           - containerPort: 8000
           env:
           - name: DATABASE_URL
             value: "postgresql://user:pass@postgres:5432/etsy_trends"
           resources:
             requests:
               memory: "1Gi"
               cpu: "500m"
             limits:
               memory: "2Gi"
               cpu: "1000m"
   ```

3. **Create service:**
   ```yaml
   apiVersion: v1
   kind: Service
   metadata:
     name: etsy-trends-service
     namespace: etsy-trends
   spec:
     selector:
       app: etsy-trends-api
     ports:
     - port: 8000
       targetPort: 8000
     type: LoadBalancer
   ```

## Configuration

### Environment Variables

**Production settings:**
```bash
# Database
DATABASE_URL=postgresql://user:password@host:5432/etsy_trends

# Security
DEBUG=false
API_SECRET_KEY=your-super-secure-random-key

# Email (Beehiiv example)
EMAIL_PROVIDER=beehiiv
BEEHIIV_API_KEY=your_api_key
BEEHIIV_PUBLICATION_ID=your_publication_id
FROM_EMAIL=trends@yourdomain.com
TO_EMAIL=recipient@example.com

# Scraping
MAX_PAGES_PER_KEYWORD=3
SCRAPING_DELAY_MIN=3
SCRAPING_DELAY_MAX=7

# Scheduling (UTC times)
SCRAPING_SCHEDULE=0 7 * * *
ANALYSIS_SCHEDULE=30 7 * * *
EMAIL_SCHEDULE=0 8 * * *

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/etsy_trends.log
```

### Database Configuration

**SQLite (Default):**
```bash
DATABASE_URL=sqlite:///./data/etsy_trends.db
```

**PostgreSQL:**
```bash
DATABASE_URL=postgresql://username:password@hostname:5432/database_name
```

**MySQL:**
```bash
DATABASE_URL=mysql://username:password@hostname:3306/database_name
```

### SSL/TLS Configuration

For production deployments with Nginx:

1. **Get SSL certificate:**
   ```bash
   # Using Let's Encrypt
   sudo certbot certonly --standalone -d yourdomain.com
   
   # Using custom certificate
   # Place cert.pem and key.pem in docker/ssl/
   ```

2. **Update nginx.conf:**
   ```nginx
   server {
       listen 443 ssl http2;
       server_name yourdomain.com;
       
       ssl_certificate /etc/nginx/ssl/cert.pem;
       ssl_certificate_key /etc/nginx/ssl/key.pem;
       
       location / {
           proxy_pass http://etsy-trends-api:8000;
           # ... other proxy settings
       }
   }
   ```

## Monitoring

### Health Checks

1. **Basic health check:**
   ```bash
   curl https://yourdomain.com/health
   ```

2. **Detailed monitoring:**
   ```bash
   curl https://yourdomain.com/api/v1/health/detailed
   ```

3. **Automated monitoring script:**
   ```bash
   #!/bin/bash
   # monitor.sh
   
   ENDPOINT="https://yourdomain.com/health"
   
   response=$(curl -s -o /dev/null -w "%{http_code}" $ENDPOINT)
   
   if [ $response -eq 200 ]; then
       echo "✅ Service is healthy"
   else
       echo "❌ Service is down (HTTP $response)"
       # Send alert (email, Slack, etc.)
   fi
   ```

### Log Management

1. **View application logs:**
   ```bash
   # Docker
   docker-compose logs -f etsy-trends-api
   
   # File-based
   tail -f logs/etsy_trends.log
   ```

2. **Log rotation setup:**
   ```bash
   # /etc/logrotate.d/etsy-trends
   /path/to/logs/etsy_trends.log {
       daily
       rotate 30
       compress
       delaycompress
       missingok
       create 644 appuser appuser
   }
   ```

### Performance Monitoring

1. **System metrics:**
   ```bash
   # CPU and memory usage
   docker stats etsy-trends-api
   
   # Disk usage
   df -h
   du -sh data/ logs/
   ```

2. **Application metrics:**
   ```bash
   # API response times
   curl -w "@curl-format.txt" -o /dev/null -s https://yourdomain.com/health
   
   # Database size
   ls -lh data/etsy_trends.db
   ```

### External Monitoring Services

**Uptime Robot:**
```bash
# Set up HTTP monitor for https://yourdomain.com/health
# Configure alerts via email/SMS
```

**Datadog/New Relic:**
```bash
# Install agent on server
# Configure custom metrics and dashboards
```

## Troubleshooting

### Common Issues

1. **Port already in use:**
   ```bash
   # Find process using port 8000
   lsof -i :8000
   
   # Kill process
   kill -9 <PID>
   
   # Or use different port
   # Edit docker-compose.yml: "8001:8000"
   ```

2. **Database connection errors:**
   ```bash
   # Check database file permissions
   ls -la data/
   
   # Reset database
   rm data/etsy_trends.db
   docker-compose restart etsy-trends-api
   ```

3. **Playwright browser issues:**
   ```bash
   # Reinstall browsers
   docker-compose exec etsy-trends-api playwright install chromium
   
   # Check browser dependencies
   docker-compose exec etsy-trends-api playwright install-deps
   ```

4. **Email sending failures:**
   ```bash
   # Test email configuration
   curl -X POST "http://localhost:8000/api/v1/email/send-test?recipient_email=test@example.com"
   
   # Check API keys in .env
   # Verify provider settings
   ```

5. **Memory issues:**
   ```bash
   # Check memory usage
   free -h
   docker stats
   
   # Increase swap if needed
   sudo fallocate -l 2G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   ```

### Debug Mode

Enable debug mode for detailed error information:

```bash
# In .env
DEBUG=true
LOG_LEVEL=DEBUG

# Restart service
docker-compose restart etsy-trends-api
```

### Log Analysis

```bash
# Check for errors
grep -i error logs/etsy_trends.log

# Monitor real-time logs
tail -f logs/etsy_trends.log | grep -i error

# Check scheduler activity
grep -i scheduler logs/etsy_trends.log

# Analyze scraping performance
grep -i "scraping completed" logs/etsy_trends.log
```

## Security

### Production Security Checklist

1. **Environment Security:**
   - [ ] Change default API secret key
   - [ ] Use strong database passwords
   - [ ] Enable firewall (ufw, security groups)
   - [ ] Regular security updates
   - [ ] Non-root user for application

2. **Application Security:**
   - [ ] Disable debug mode in production
   - [ ] Use HTTPS with valid certificates
   - [ ] Implement rate limiting
   - [ ] Validate all inputs
   - [ ] Secure API endpoints

3. **Data Security:**
   - [ ] Regular database backups
   - [ ] Encrypt sensitive data
   - [ ] Secure log files
   - [ ] Monitor access logs
   - [ ] Implement data retention policies

### Firewall Configuration

**Ubuntu/Debian:**
```bash
# Enable UFW
sudo ufw enable

# Allow SSH
sudo ufw allow 22

# Allow HTTP/HTTPS
sudo ufw allow 80
sudo ufw allow 443

# Allow application port (if needed)
sudo ufw allow 8000

# Check status
sudo ufw status
```

**AWS Security Groups:**
- Port 22: SSH (your IP only)
- Port 80: HTTP (0.0.0.0/0)
- Port 443: HTTPS (0.0.0.0/0)
- Port 8000: Application (0.0.0.0/0 or behind load balancer)

### Backup Strategy

1. **Database backups:**
   ```bash
   #!/bin/bash
   # backup.sh
   
   DATE=$(date +%Y%m%d_%H%M%S)
   
   # SQLite backup
   cp data/etsy_trends.db backups/etsy_trends_$DATE.db
   
   # PostgreSQL backup
   pg_dump $DATABASE_URL > backups/etsy_trends_$DATE.sql
   
   # Compress and upload to cloud storage
   gzip backups/etsy_trends_$DATE.*
   aws s3 cp backups/ s3://your-backup-bucket/ --recursive
   ```

2. **Automated backups:**
   ```bash
   # Add to crontab
   0 2 * * * /path/to/backup.sh
   ```

### Update Strategy

1. **Application updates:**
   ```bash
   # Pull latest changes
   git pull origin main
   
   # Rebuild and restart
   docker-compose build etsy-trends-api
   docker-compose up -d etsy-trends-api
   
   # Verify deployment
   curl http://localhost:8000/health
   ```

2. **System updates:**
   ```bash
   # Update system packages
   sudo apt update && sudo apt upgrade -y
   
   # Update Docker
   sudo apt install docker.io docker-compose-v2
   
   # Restart services
   docker-compose restart
   ```

---

This deployment guide covers the most common scenarios. For specific cloud providers or custom requirements, adapt the instructions accordingly. Always test deployments in a staging environment before production.