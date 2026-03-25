# House Tracking Backend - Internal Revenue Services Cameroon

## Overview
Backend API for the House Tracking mobile application that pairs GPS positions with OSM polygons and collects property information.

## Features
- GPS location tracking and polygon matching
- Property information management
- Photo upload and storage
- User authentication
- Offline data synchronization

## Tech Stack
- **Framework**: FastAPI
- **Database**: PostgreSQL with PostGIS
- **Authentication**: JWT tokens
- **File Storage**: Local storage for photos

## Setup

### Prerequisites
- Python 3.9+
- PostgreSQL 14+ with PostGIS extension
- Virtual environment

### Installation

1. Create and activate virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure database:
- Update `.env` file with your PostgreSQL credentials
- Ensure PostGIS extension is enabled in your database

4. Run migrations:
```bash
alembic upgrade head
```

5. Start the server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/register` - User registration
- `POST /api/auth/refresh` - Refresh token

### Location & Polygon Matching
- `POST /api/location/check-in` - Check current GPS position and find matching polygon
- `GET /api/location/nearby-polygons` - Get nearby polygons for a GPS coordinate

### Property Management
- `GET /api/properties` - List all properties
- `GET /api/properties/{id}` - Get property details
- `POST /api/properties` - Create new property record
- `PUT /api/properties/{id}` - Update property
- `DELETE /api/properties/{id}` - Delete property
- `POST /api/properties/{id}/photos` - Upload property photos

### Offline Sync
- `POST /api/sync/properties` - Sync offline property data
- `POST /api/sync/photos` - Sync offline photos

## Database Schema

### Tables
- `users` - Application users
- `polygons` - OSM house polygons with immatriculation numbers
- `properties` - Property information linked to polygons
- `property_photos` - Photos of properties (front and side views)
- `gps_logs` - GPS tracking history

## Security
- JWT-based authentication
- Password hashing with bcrypt
- CORS configuration for mobile app
- Input validation and sanitization

## Optimization for IRS Cameroon
- Batch processing for polygon matching
- Geospatial indexing with PostGIS
- Compression for photo uploads
- Offline-first architecture support
- Efficient database queries with proper indexing
