#!/bin/bash

# Etsy Trend Radar - Linux Deployment Script
# This script sets up the complete automated system

echo "🚀 Starting Etsy Trend Radar Deployment..."

# Update system packages
echo "📦 Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install Docker and Docker Compose
echo "🐳 Installing Docker..."
sudo apt install -y docker.io docker-compose
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -aG docker $USER

# Install required system dependencies
echo "🔧 Installing system dependencies..."
sudo apt install -y curl git python3 python3-pip

# Install Playwright dependencies
echo "🎭 Installing Playwright system dependencies..."
sudo apt install -y \
    libnss3 \
    libnspr4 \
    libatk-bridge2.0-0 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    libgbm1 \
    libxss1 \
    libasound2

# Create necessary directories
echo "📁 Creating project directories..."
mkdir -p data logs

# Set proper permissions
echo "🔒 Setting permissions..."
chmod 755 data logs
chmod +x scripts/*.sh

# Copy production environment file
echo "⚙️ Setting up production configuration..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Created .env file - please configure your email settings!"
fi

# Build Docker images
echo "🏗️ Building Docker containers..."
docker-compose build

# Install Playwright browsers in container
echo "🎭 Installing Playwright browsers..."
docker-compose run --rm etsy-trends-api python -m playwright install chromium
docker-compose run --rm etsy-trends-api python -m playwright install-deps chromium

echo "✅ Deployment setup complete!"
echo ""
echo "Next steps:"
echo "1. Configure your Beehiiv credentials in .env file"
echo "2. Run: docker-compose up -d"
echo "3. Test: curl http://localhost:8000/health"
echo ""
echo "🎯 Your automated Etsy Trend Radar will be ready!"