# 🚀 Cloud Deployment Guide - Railway & Render

Your Etsy Trend Radar is now ready for cloud deployment! Choose between Railway (recommended) or Render.

## 🚆 Option 1: Railway.app (Recommended)

### Benefits:
- ✅ $5/month for full automation
- ✅ Excellent for background jobs
- ✅ Simple Git-based deployment  
- ✅ Built-in environment variables

### Deployment Steps:

1. **Create GitHub Repository**
   - Go to GitHub.com and create new repository
   - Upload all project files (use the files in this folder)

2. **Deploy to Railway**
   - Go to [railway.app](https://railway.app)
   - Sign up with GitHub
   - Click "New Project" → "Deploy from GitHub repo"
   - Select your repository

3. **Configure Environment Variables**
   ```
   BEEHIIV_API_KEY=your_beehiiv_api_key
   BEEHIIV_PUBLICATION_ID=your_publication_id  
   TO_EMAIL=your-email@example.com
   FROM_EMAIL=trends@etsyradar.com
   EMAIL_PROVIDER=beehiiv
   ```

4. **Deploy & Test**
   - Railway will auto-deploy
   - Visit your app URL + `/health` to test
   - Check `/docs` for API documentation

---

## 🎨 Option 2: Render.com

### Benefits:
- ✅ Free tier available (limited hours)
- ✅ Easy setup
- ✅ Auto-deployment from Git

### Deployment Steps:

1. **Create GitHub Repository**
   - Same as Railway - upload all files

2. **Deploy to Render**
   - Go to [render.com](https://render.com)
   - Sign up with GitHub
   - Click "New" → "Web Service"
   - Connect your GitHub repo

3. **Use render.yaml Config**
   - Render will auto-detect the `render.yaml` file
   - Most settings are pre-configured

4. **Add Environment Variables**
   ```
   BEEHIIV_API_KEY=your_beehiiv_api_key
   BEEHIIV_PUBLICATION_ID=your_publication_id
   TO_EMAIL=your-email@example.com
   ```

---

## 🔧 Post-Deployment Setup

### Add Keywords via API:
```bash
# Replace YOUR_APP_URL with your actual deployed URL

curl -X POST "YOUR_APP_URL/api/v1/keywords/" \
  -H "Content-Type: application/json" \
  -d '{"keyword": "handmade jewelry", "is_active": true, "priority": 1}'

curl -X POST "YOUR_APP_URL/api/v1/keywords/" \
  -H "Content-Type: application/json" \
  -d '{"keyword": "vintage clothing", "is_active": true, "priority": 1}'

curl -X POST "YOUR_APP_URL/api/v1/keywords/" \
  -H "Content-Type: application/json" \
  -d '{"keyword": "home decor", "is_active": true, "priority": 1}'
```

### Test the System:
```bash
# Health check
curl YOUR_APP_URL/health

# Trigger manual scraping
curl -X POST YOUR_APP_URL/api/v1/scraping/trigger

# Check scheduler status  
curl YOUR_APP_URL/api/v1/scheduler/status
```

## 📅 Automation Schedule

Once deployed, your system will automatically:
- **7:00 AM UTC**: Daily Etsy scraping
- **7:30 AM UTC**: Trend analysis  
- **8:00 AM UTC**: Email reports sent
- **Every 30 min**: Health checks

## 🎯 What You Get

✅ **Fully automated trend detection**  
✅ **Daily email reports with top trends**  
✅ **REST API for manual control**  
✅ **24/7 monitoring and health checks**  
✅ **Scalable cloud infrastructure**

Your Etsy Trend Radar will be operational within 10 minutes of deployment!