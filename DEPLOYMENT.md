# Deployment Guide - House Tracking System
## Internal Revenue Services of Cameroon

## Production Deployment Checklist

### 1. Backend Server Setup

#### Server Requirements
- Ubuntu 20.04+ LTS
- 4+ GB RAM
- 2+ CPU cores
- 50+ GB storage
- PostgreSQL 14+
- Python 3.9+

#### Installation Steps

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install PostgreSQL and PostGIS
sudo apt install postgresql postgresql-contrib postgis -y

# Enable and start PostgreSQL
sudo systemctl enable postgresql
sudo systemctl start postgresql

# Install Python and dependencies
sudo apt install python3-pip python3-venv python3-dev -y

# Install Node.js (for future frontend needs)
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs
```

#### Database Setup

```bash
# Login to PostgreSQL
sudo -u postgres psql

# Create database
CREATE DATABASE house_tracking;

# Create user
CREATE USER house_user WITH PASSWORD 'strong_password_here';

# Grant privileges
GRANT ALL PRIVILEGES ON DATABASE house_tracking TO house_user;

# Enable PostGIS
\c house_tracking
CREATE EXTENSION IF NOT EXISTS postgis;

# Exit
\q
```

#### Backend Deployment

```bash
# Clone or upload project
cd /var/www/house-tracking/backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure production environment
cp .env.example .env
nano .env

# Update .env with:
# - Production database credentials
# - Strong SECRET_KEY
# - DEBUG=False
# - Production ALLOWED_ORIGINS

# Initialize database
python init_db.py

# Test the server
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

#### Nginx Configuration

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /uploads/ {
        alias /var/www/house-tracking/backend/uploads/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

#### SSL with Let's Encrypt

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx -y

# Obtain certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal (already configured by Certbot)
sudo systemctl enable certbot.timer
```

#### Systemd Service

Create `/etc/systemd/system/house-tracking.service`:

```ini
[Unit]
Description=House Tracking API
After=network.target postgresql.service

[Service]
Type=notify
User=www-data
WorkingDirectory=/var/www/house-tracking/backend
Environment="PATH=/var/www/house-tracking/backend/venv/bin"
ExecStart=/var/www/house-tracking/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable house-tracking
sudo systemctl start house-tracking

# Check status
sudo systemctl status house-tracking

# View logs
sudo journalctl -u house-tracking -f
```

### 2. Database Backup Strategy

#### Automated Backups

Create `/usr/local/bin/backup-house-tracking.sh`:

```bash
#!/bin/bash

# Configuration
DB_NAME="house_tracking"
DB_USER="postgres"
BACKUP_DIR="/var/backups/house-tracking"
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory if not exists
mkdir -p $BACKUP_DIR

# Backup database
pg_dump -U $DB_USER -d $DB_NAME -Fc > $BACKUP_DIR/backup_$DATE.sql

# Backup uploads
rsync -av /var/www/house-tracking/backend/uploads/ $BACKUP_DIR/uploads_$DATE/

# Keep only last 7 days
find $BACKUP_DIR -type f -mtime +7 -delete

echo "Backup completed: $DATE"
```

Add to crontab:
```bash
0 2 * * * /usr/local/bin/backup-house-tracking.sh
```

### 3. Mobile App Distribution

#### Build Android APK

```bash
cd mobile

# Configure app.json with production settings
{
  "expo": {
    "name": "House Tracking IRS",
    "slug": "house-tracking",
    "version": "1.0.0",
    "orientation": "portrait",
    "icon": "./assets/icon.png",
    "splash": {
      "image": "./assets/splash.png"
    },
    "android": {
      "package": "cm.irs.housetracking",
      "googleServicesFile": "./google-services.json"
    },
    "ios": {
      "bundleIdentifier": "cm.irs.housetracking"
    },
    "updates": {
      "url": "https://u.expo.dev/YOUR-ACCOUNT-ID"
    }
  }
}

# Build APK
npx expo build:android

# Or build for store
npx eas build --platform android
```

#### Build iOS IPA

```bash
# Build for iOS (requires Mac)
npx expo build:ios

# Or build for store
npx eas build --platform ios
```

#### Distribution Options

1. **Google Play Store**
   - Create developer account ($25 one-time)
   - Upload AAB file
   - Set up app listing
   - Submit for review

2. **Apple App Store**
   - Create developer account ($99/year)
   - Upload to App Store Connect
   - Submit for review

3. **Internal Distribution**
   - Use EAS Submit for managed distribution
   - Direct APK distribution to field agents
   - Use MDM (Mobile Device Management) for enterprise

### 4. Monitoring and Logging

#### Application Logging

Configure logging in `app/main.py`:

```python
import logging
from logging.handlers import RotatingFileHandler

logging.basicConfig(
    level=logging.INFO,
    handlers=[
        RotatingFileHandler(
            '/var/log/house-tracking/app.log',
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        ),
        logging.StreamHandler()
    ],
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

#### System Monitoring

```bash
# Install monitoring tools
sudo apt install htop iotop nethogs -y

# Check disk space
df -h

# Check memory usage
free -h

# Check PostgreSQL connections
sudo -u postgres psql -c "SELECT count(*) FROM pg_stat_activity;"
```

#### Error Tracking

Integrate Sentry for error tracking:

```bash
# Install Sentry
pip install sentry-sdk[fastapi]

# Configure in app/main.py
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

sentry_sdk.init(
    dsn="your-sentry-dsn",
    integrations=[FastApiIntegration()],
    traces_sample_rate=1.0
)
```

### 5. Security Hardening

#### Firewall Configuration

```bash
# Install UFW
sudo apt install ufw -y

# Enable firewall
sudo ufw enable

# Allow SSH
sudo ufw allow ssh

# Allow HTTP/HTTPS
sudo ufw allow 'Nginx Full'

# Allow PostgreSQL (local only)
sudo ufw allow from 127.0.0.1 to any port 5432

# Status
sudo ufw status
```

#### Database Security

Edit `/etc/postgresql/14/main/pg_hba.conf`:

```conf
# Local connections
local   all             postgres                                peer
local   all             all                                     peer

# IPv4 local connections
host    house_tracking  house_user  127.0.0.1/32            md5

# IPv6 local connections
host    house_tracking  house_user  ::1/128                 md5
```

#### File Permissions

```bash
# Set proper permissions
sudo chown -R www-data:www-data /var/www/house-tracking
sudo chmod -R 750 /var/www/house-tracking
sudo chmod 600 /var/www/house-tracking/backend/.env
sudo chmod 750 /var/www/house-tracking/backend/uploads
```

### 6. Performance Optimization

#### PostgreSQL Tuning

Edit `/etc/postgresql/14/main/postgresql.conf`:

```conf
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
max_connections = 200

# WAL settings
wal_buffers = 16MB
checkpoint_completion_target = 0.9

# Autovacuum
autovacuum_max_workers = 3
```

#### Gunicorn Configuration

Create `/etc/gunicorn/house-tracking.conf`:

```python
bind = "127.0.0.1:8000"
workers = 4
worker_class = "uvicorn.workers.UvicornWorker"
accesslog = "/var/log/house-tracking/access.log"
errorlog = "/var/log/house-tracking/error.log"
loglevel = "info"
max_requests = 1000
max_requests_jitter = 100
```

### 7. Load Testing

```bash
# Install Apache Bench
sudo apt install apache2-utils -y

# Test API endpoint
ab -n 1000 -c 50 http://your-domain.com/api/health

# Or use wrk
sudo apt install wrk -y
wrk -t4 -c100 -d30s http://your-domain.com/api/health
```

### 8. Disaster Recovery

#### Backup Verification

Test restore procedure monthly:

```bash
# Restore database from backup
pg_restore -U postgres -d house_tracking /var/backups/house-tracking/backup_YYYYMMDD_HHMMSS.sql

# Verify data
sudo -u postgres psql -d house_tracking -c "SELECT COUNT(*) FROM properties;"
```

#### Failover Plan

1. Document all credentials and access points
2. Maintain secondary server ready for deployment
3. Keep database backups off-site
4. Test recovery procedure quarterly

### 9. Training and Documentation

#### Field Agent Training

- GPS activation and usage
- Property data entry
- Photo capture requirements
- Offline data collection
- Troubleshooting common issues

#### Administrator Training

- User management
- Data verification
- Report generation
- System monitoring
- Backup and recovery

### 10. Compliance and Legal

- Data protection compliance
- Privacy policy implementation
- User consent management
- Data retention policies
- Audit trail maintenance

## Support Contacts

- **Technical Support**: [Contact information]
- **Database Admin**: [Contact information]
- **System Admin**: [Contact information]
- **Emergency Contact**: [Contact information]

## Version History

- v1.0.0 (March 2026) - Initial production release

---

**Document Classification**: Internal Use Only  
**Last Updated**: March 2026  
**Next Review**: June 2026
