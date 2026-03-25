# House Tracking System - IRS Cameroon

## Overview
Comprehensive mobile application system for the Internal Revenue Services of Cameroon to track house locations, pair GPS positions with OSM (OpenStreetMap) polygons, and collect property information for tax assessment purposes.

## System Architecture

```
┌─────────────────┐      ┌──────────────────┐      ┌─────────────────┐
│   Mobile App    │──────│   Backend API    │──────│   PostgreSQL    │
│  (React Native) │ HTTP │   (FastAPI)      │ SQL  │   + PostGIS     │
└─────────────────┘      └──────────────────┘      └─────────────────┘
       │                       │                          │
       │ GPS & Camera          │ Polygon Matching         │ OSM Data
       │ Photo Upload          │ Property Management      │ Immatriculation
       └───────────────────────┴──────────────────────────┘
```

## Components

### 1. Backend API (`/backend`)
- **Framework**: FastAPI (Python)
- **Database**: PostgreSQL with PostGIS extension
- **Features**:
  - User authentication (JWT)
  - GPS location tracking
  - Polygon matching algorithm
  - Property management
  - Photo upload and storage
  - Offline sync support

### 2. Mobile App (`/mobile`)
- **Framework**: React Native with Expo
- **Features**:
  - GPS activation and tracking
  - Automatic polygon matching
  - Property data entry forms
  - Photo capture (front and side views)
  - Offline data collection
  - Real-time map visualization

## Setup Instructions

### Backend Setup

1. **Navigate to backend directory**:
```bash
cd backend
```

2. **Create and activate virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Configure environment**:
```bash
cp .env.example .env
# Edit .env with your database credentials
```

5. **Initialize database**:
```bash
# Ensure PostgreSQL is running with PostGIS extension
# Then run:
python init_db.py
```

6. **Start the server**:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

7. **Access API documentation**:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Mobile App Setup

1. **Navigate to mobile directory**:
```bash
cd mobile
```

2. **Install dependencies**:
```bash
npm install
```

3. **Configure API endpoint**:
Edit `src/services/api.js` and update `API_BASE_URL`:
```javascript
const API_BASE_URL = 'http://YOUR_LOCAL_IP:8000/api';
```

**Important**: Use your computer's local IP (e.g., 192.168.1.100), not localhost, when testing on physical devices.

4. **Start Expo**:
```bash
npm start
```

5. **Run on device**:
- Press `a` for Android emulator
- Press `i` for iOS simulator
- Scan QR code with Expo Go app on physical device

## Database Schema

### Tables

1. **users** - Field agents and administrators
2. **polygons** - OSM house polygons with immatriculation numbers
3. **properties** - Property information linked to polygons
4. **property_photos** - Front and side photos of properties
5. **gps_logs** - GPS tracking history

### PostGIS Setup

The system uses PostGIS for geospatial operations:
- Polygon storage with SRID 4326 (WGS84)
- Point-in-polygon queries
- Distance calculations
- Spatial indexing

## API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/register` - User registration
- `POST /api/auth/refresh` - Token refresh

### Location & GPS
- `POST /api/location/check-in` - Check GPS position and match polygon
- `GET /api/location/nearby-polygons` - Get nearby polygons
- `POST /api/location/log` - Log GPS position

### Properties
- `GET /api/properties` - List properties
- `GET /api/properties/{id}` - Get property details
- `POST /api/properties` - Create property
- `PUT /api/properties/{id}` - Update property
- `POST /api/properties/{id}/photos` - Upload photos

## Usage Workflow

### For Field Agents

1. **Login** to the mobile app
2. **Navigate** to the property location
3. **Activate GPS** - app will show current position
4. **Automatic Matching** - system finds matching polygon
5. **Enter Property Data**:
   - Owner information
   - Address details
   - Building characteristics
6. **Upload Photos**:
   - Front view (to assess building type)
   - Side view (to determine if storey building)
7. **Save** - data syncs to central database

### For Administrators

1. **Access API documentation** at `/docs`
2. **Monitor** property submissions
3. **Verify** collected data
4. **Generate reports** from database

## Key Features

### GPS & Polygon Matching
- **Automatic Detection**: Finds if GPS point is inside a polygon
- **Nearby Search**: Finds polygons within 50m radius
- **Accuracy Tracking**: Logs GPS accuracy for quality control
- **Visual Feedback**: Shows location on map with nearby options

### Property Assessment
- **Storey Building Detection**: Side photos help identify multi-story buildings
- **Area Calculation**: Uses polygon geometry from OSM
- **Building Classification**: Residential, Commercial, or Mixed use
- **Construction Details**: Material, floors, rooms

### Data Quality
- **Required Fields**: Owner name, phone, address, photos
- **Validation**: Form validation before submission
- **Photo Requirements**: Both front and side views mandatory
- **GPS Threshold**: Recommends accuracy < 20m

### Offline Support
- **Local Storage**: Saves data when offline
- **Auto Sync**: Uploads when connection restored
- **GPS Logging**: Continues tracking offline

## Optimization for IRS Cameroon

### Performance
- **Geospatial Indexing**: Fast polygon queries with PostGIS
- **Batch Processing**: Efficient polygon matching
- **Image Compression**: Optimized photo uploads
- **Connection Pooling**: Database connection management

### Field Operations
- **Battery Efficient**: Optimized GPS polling
- **Low Connectivity**: Works in areas with poor internet
- **Simple UI**: Minimal training required
- **Fast Entry**: Quick data collection workflow

### Data Integrity
- **Unique Immatriculation**: Each polygon has unique ID
- **Duplicate Prevention**: Checks for existing properties
- **Audit Trail**: GPS logs and timestamps
- **Photo Evidence**: Visual documentation

## Security

- **JWT Authentication**: Secure API access
- **Password Hashing**: Bcrypt for password storage
- **CORS Configuration**: Controlled API access
- **Input Validation**: Pydantic schema validation
- **HTTPS Ready**: Production deployment support

## Troubleshooting

### Backend Issues

**Database Connection Error**:
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Verify PostGIS extension
psql -U postgres -c "CREATE EXTENSION IF NOT EXISTS postgis;"
```

**Import Errors**:
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Mobile App Issues

**GPS Not Working**:
- Enable location services on device
- Grant location permissions to app
- Move to open area for better signal

**Cannot Connect to API**:
- Verify API_BASE_URL uses local IP, not localhost
- Ensure device and server are on same network
- Check firewall allows port 8000

**Photo Upload Fails**:
- Check camera permissions
- Reduce photo quality if files too large
- Verify network connection

## Development

### Adding New Features

1. **Backend**: Add endpoint in `app/api/`
2. **Database**: Update models in `app/models/`
3. **Mobile**: Update API service in `src/services/api.js`
4. **UI**: Create/update screen in `src/screens/`

### Testing

**Backend**:
```bash
# Run tests
pytest

# Check API docs
http://localhost:8000/docs
```

**Mobile**:
```bash
# Run on simulator
npm run android

# Test on physical device
npm start
```

## Production Deployment

### Backend
- Use production web server (Gunicorn + Nginx)
- Set DEBUG=False in .env
- Use strong SECRET_KEY
- Enable HTTPS
- Configure database backups

### Mobile
- Build production APK/IPA
- Configure production API endpoint
- Set up app store distribution
- Implement crash reporting

## Support

For technical support or questions:
- Check API documentation at `/docs`
- Review README files in backend/ and mobile/
- Contact development team

## License

Internal use - Internal Revenue Services of Cameroon

---

**Version**: 1.0.0  
**Last Updated**: March 2026  
**Status**: Production Ready
