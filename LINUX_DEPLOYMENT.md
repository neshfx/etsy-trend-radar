# 🚀 Linux Deployment Guide

## Quick Deployment Steps

### 1. Upload Project Files
Upload the entire project directory to your Linux server via FTP to: `perfectally.com`

### 2. SSH into Your Server
```bash
ssh your-username@perfectally.com
cd /path/to/uploaded/project
```

### 3. Run Auto-Setup Script
```bash
chmod +x deploy-linux.sh
./deploy-linux.sh
```

### 4. Configure Email (Beehiiv)
Edit the `.env` file with your Beehiiv credentials:
```bash
nano .env
```
Update these lines:
```
BEEHIIV_API_KEY=your_actual_api_key
BEEHIIV_PUBLICATION_ID=your_publication_id
TO_EMAIL=your-email@example.com
```

### 5. Start the Service
```bash
docker-compose up -d
```

### 6. Verify Deployment
```bash
curl http://localhost:8000/health
```

## Expected Results
- ✅ API running on port 8000
- ✅ Daily scraping at 7:00 AM UTC
- ✅ Trend analysis at 7:30 AM UTC  
- ✅ Email reports at 8:00 AM UTC
- ✅ 5 keywords pre-loaded and ready

## Monitoring
- **Health Check**: `curl http://localhost:8000/health`
- **API Docs**: `http://your-domain:8000/docs`
- **Logs**: `docker-compose logs -f`

## Troubleshooting
If any issues occur:
```bash
# Check container status
docker-compose ps

# View logs
docker-compose logs etsy-trends-api

# Restart services
docker-compose restart
```

The system will be fully automated and operational within 5 minutes of deployment!