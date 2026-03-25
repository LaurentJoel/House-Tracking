#!/bin/bash

# House Tracking System - Setup Script
# For Internal Revenue Services of Cameroon

echo "=========================================="
echo "House Tracking System Setup"
echo "IRS Cameroon"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1;
}

# Check Python
if ! command_exists python3; then
    echo -e "${RED}Error: Python 3 is not installed${NC}"
    exit 1
fi

# Check Node.js
if ! command_exists node; then
    echo -e "${RED}Error: Node.js is not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python found: $(python3 --version)${NC}"
echo -e "${GREEN}✓ Node.js found: $(node --version)${NC}"
echo ""

# Setup Backend
echo -e "${YELLOW}Setting up Backend...${NC}"
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing backend dependencies..."
pip install -r requirements.txt

# Copy environment file
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo -e "${YELLOW}Please update .env with your database credentials${NC}"
fi

cd ..

# Setup Mobile App
echo ""
echo -e "${YELLOW}Setting up Mobile App...${NC}"
cd mobile

# Install dependencies
echo "Installing mobile app dependencies..."
npm install

cd ..

echo ""
echo -e "${GREEN}==========================================${NC}"
echo -e "${GREEN}Setup Complete!${NC}"
echo -e "${GREEN}==========================================${NC}"
echo ""
echo "Next Steps:"
echo ""
echo "1. Configure Database:"
echo "   - Install PostgreSQL with PostGIS extension"
echo "   - Update backend/.env with your database credentials"
echo "   - Run: cd backend && source venv/bin/activate && python init_db.py"
echo ""
echo "2. Start Backend Server:"
echo "   cd backend"
echo "   source venv/bin/activate"
echo "   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "3. Configure Mobile App:"
echo "   - Update mobile/src/services/api.js with your server IP"
echo "   - Example: const API_BASE_URL = 'http://192.168.1.100:8000/api';"
echo ""
echo "4. Start Mobile App:"
echo "   cd mobile"
echo "   npm start"
echo ""
echo "5. Access API Documentation:"
echo "   http://localhost:8000/docs"
echo ""
echo "For detailed instructions, see README.md"
echo ""
