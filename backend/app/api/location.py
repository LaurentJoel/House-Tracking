from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import logging

from ..database import get_db
from ..models import User, Polygon, Property, GPSLog
from ..schemas.location import (
    GPSLocation,
    CheckInRequest,
    CheckInResponse,
    NearbyPolygonsResponse,
    NearbyPolygon,
    GPSLogCreate,
    GPSLogResponse
)
from ..utils.security import get_current_user
from ..utils.geospatial import (
    point_in_polygon,
    find_nearest_polygons,
    check_polygon_has_property,
    get_polygon_wkt
)

router = APIRouter(prefix="/location", tags=["Location & GPS"])
logger = logging.getLogger(__name__)


@router.post("/check-in", response_model=CheckInResponse)
async def check_in(
    check_in_data: CheckInRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Check current GPS position and find matching polygon.
    This is the main endpoint for field agents to pair their location with a house.
    """
    latitude = check_in_data.latitude
    longitude = check_in_data.longitude
    
    # Log GPS position
    gps_log = GPSLog(
        user_id=current_user.id,
        latitude=latitude,
        longitude=longitude,
        altitude=check_in_data.altitude,
        accuracy=check_in_data.accuracy
    )
    db.add(gps_log)
    
    # First, try to find if point is inside a polygon
    result = point_in_polygon(db, latitude, longitude)
    
    if result:
        polygon, distance = result
        
        # Check if polygon already has a property
        has_property = check_polygon_has_property(db, str(polygon.id))
        
        if has_property:
            return CheckInResponse(
                matched=True,
                polygon_id=polygon.id,
                immatriculation_number=polygon.immatriculation_number,
                distance_meters=distance,
                message=f"Location matched with existing property: {polygon.immatriculation_number}"
            )
        else:
            return CheckInResponse(
                matched=True,
                polygon_id=polygon.id,
                immatriculation_number=polygon.immatriculation_number,
                distance_meters=distance,
                message=f"Location matched with polygon: {polygon.immatriculation_number}. Ready for data entry."
            )
    
    # If not inside a polygon, find nearest polygons
    nearest = find_nearest_polygons(db, latitude, longitude, radius_meters=50.0, limit=1)
    
    if nearest:
        polygon, distance = nearest[0]
        has_property = check_polygon_has_property(db, str(polygon.id))
        
        if distance <= 20.0:  # Within 20 meters
            if has_property:
                return CheckInResponse(
                    matched=True,
                    polygon_id=polygon.id,
                    immatriculation_number=polygon.immatriculation_number,
                    distance_meters=distance,
                    message=f"Nearby existing property found: {polygon.immatriculation_number} ({distance:.2f}m away)"
                )
            else:
                return CheckInResponse(
                    matched=True,
                    polygon_id=polygon.id,
                    immatriculation_number=polygon.immatriculation_number,
                    distance_meters=distance,
                    message=f"Nearby polygon found: {polygon.immatriculation_number} ({distance:.2f}m away). Ready for data entry."
                )
    
    db.commit()
    
    return CheckInResponse(
        matched=False,
        message="No matching polygon found within 50 meters. Please verify GPS signal and try again."
    )


@router.get("/nearby-polygons", response_model=NearbyPolygonsResponse)
async def get_nearby_polygons(
    latitude: float,
    longitude: float,
    radius: float = 100.0,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get nearby polygons for a GPS coordinate.
    Useful for manual selection if automatic matching fails.
    """
    polygons = find_nearest_polygons(db, latitude, longitude, radius_meters=radius, limit=limit)
    
    nearby_polygons = []
    for polygon, distance in polygons:
        wkt = get_polygon_wkt(db, str(polygon.id))
        has_property = check_polygon_has_property(db, str(polygon.id))
        
        nearby_polygons.append(NearbyPolygon(
            id=polygon.id,
            immatriculation_number=polygon.immatriculation_number,
            distance_meters=distance,
            geometry=wkt or ""
        ))
    
    return NearbyPolygonsResponse(
        latitude=latitude,
        longitude=longitude,
        polygons=nearby_polygons,
        count=len(nearby_polygons)
    )


@router.post("/log", response_model=GPSLogResponse)
async def log_gps_position(
    gps_data: GPSLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Log a GPS position without polygon matching.
    Useful for tracking agent movements.
    """
    gps_log = GPSLog(
        user_id=current_user.id,
        latitude=gps_data.latitude,
        longitude=gps_data.longitude,
        altitude=gps_data.altitude,
        accuracy=gps_data.accuracy,
        property_id=gps_data.property_id
    )
    
    db.add(gps_log)
    db.commit()
    db.refresh(gps_log)
    
    return gps_log
