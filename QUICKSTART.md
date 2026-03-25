# Quick Start Guide - House Tracking System
## Internal Revenue Services of Cameroon

## 🚀 5-Minute Setup

### Prerequisites
- Python 3.9+
- Node.js 18+
- PostgreSQL 14+ with PostGIS

### Step 1: Run Setup Script
```bash
cd /home/cenia/HouseTracking
./setup.sh
```

### Step 2: Configure Database
```bash
# Install PostgreSQL with PostGIS
sudo apt install postgresql postgresql-contrib postgis

# Create database
sudo -u postgres psql
CREATE DATABASE house_tracking;
CREATE USER house_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE house_tracking TO house_user;
\c house_tracking
CREATE EXTENSION IF NOT EXISTS postgis;
\q
```

### Step 3: Update Backend Configuration
```bash
cd backend
nano .env
```

Update these values:
```
DATABASE_URL=postgresql://house_user:your_password@localhost:5432/house_tracking
SECRET_KEY=your-very-secret-key-here
ALLOWED_ORIGINS=http://localhost:19006,http://your-ip:19006
```

### Step 4: Initialize Database
```bash
source venv/bin/activate
python init_db.py
```

### Step 5: Start Backend Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

✅ Backend running at: http://localhost:8000/docs

### Step 6: Configure Mobile App
```bash
cd ../mobile
nano src/services/api.js
```

Update line 4:
```javascript
const API_BASE_URL = 'http://YOUR_LOCAL_IP:8000/api';
// Example: const API_BASE_URL = 'http://192.168.1.100:8000/api';
```

**Important**: Find your local IP:
```bash
ip addr show | grep "inet "
# Look for 192.168.x.x or 10.x.x.x
```

### Step 7: Start Mobile App
```bash
npm start
```

Then:
- Press **a** for Android
- Press **i** for iOS
- Scan QR code with Expo Go app

---

## 📱 First Time Usage

### 1. Login
- **Username**: admin
- **Password**: admin123

### 2. GPS Check-In
1. Tap **GPS Check-In**
2. Grant location permissions
3. Tap **Get GPS Signal**
4. Wait for GPS accuracy < 20m
5. Tap **Check Location**

### 3. Enter Property Data
1. Fill in owner information
2. Enter address details
3. Specify building characteristics
4. Upload front and side photos
5. Tap **Save Property**

---

## 🔧 Common Issues

### Backend Won't Start
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Check PostGIS is installed
psql -U postgres -c "SELECT PostGIS_Version();"

# Check Python environment
which python
which uvicorn
```

### Mobile App Can't Connect
1. **Use local IP, not localhost**
   - ❌ http://localhost:8000/api
   - ✅ http://192.168.1.100:8000/api

2. **Check firewall**
   ```bash
   sudo ufw allow 8000
   ```

3. **Verify same network**
   - Phone and computer must be on same WiFi

### GPS Not Working
- Enable GPS on device
- Grant location permissions
- Move outdoors for better signal
- Wait 30-60 seconds for accuracy

---

## 📊 Test the System

### 1. Test Backend API
```bash
# Health check
curl http://localhost:8000/health

# View API docs
open http://localhost:8000/docs
```

### 2. Test Mobile App
1. Login with admin credentials
2. Navigate to GPS Check-In screen
3. Verify GPS signal appears
4. Check nearby polygons endpoint works

---

## 🎯 Next Steps

### For Development
1. Add OSM polygon data to database
2. Create additional user accounts
3. Test offline functionality
4. Customize forms for specific needs

### For Production
1. Follow DEPLOYMENT.md for production setup
2. Configure SSL/HTTPS
3. Set up database backups
4. Deploy mobile app to field agents

### For Training
1. Review USER_MANUAL.md
2. Train field agents on GPS usage
3. Practice photo capture techniques
4. Test offline data collection

---

## 📞 Support

- **API Docs**: http://localhost:8000/docs
- **User Manual**: USER_MANUAL.md
- **Deployment Guide**: DEPLOYMENT.md
- **Main README**: README.md

---

**Ready to track houses! 🏠📍**
