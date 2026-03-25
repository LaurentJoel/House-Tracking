from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import os

from .database import engine, Base
from .api import auth, location, properties, data
from .models import User, Polygon, Property, PropertyPhoto, GPSLog, AdminBoundary, AirbnbListing, MercurialePrice

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting House Tracking API - IRS Cameroon")
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    
    yield
    
    # Shutdown
    logger.info("Shutting down House Tracking API")


# Create FastAPI app
app = FastAPI(
    title=os.getenv("APP_NAME", "House Tracking API - IRS Cameroon"),
    version=os.getenv("APP_VERSION", "1.0.0"),
    description="API for house tracking and GPS location pairing with OSM polygons",
    lifespan=lifespan
)

# CORS configuration
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:19006").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(location.router, prefix="/api")
app.include_router(properties.router, prefix="/api")
app.include_router(data.router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "House Tracking API - IRS Cameroon",
        "version": os.getenv("APP_VERSION", "1.0.0"),
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "House Tracking API"
    }
