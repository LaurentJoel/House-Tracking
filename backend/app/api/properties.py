from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import os
import shutil
from datetime import datetime
from pathlib import Path
import logging
import aiofiles

from ..database import get_db
from ..models import User, Polygon, Property, PropertyPhoto
from ..schemas.property import (
    PropertyCreate,
    PropertyUpdate,
    PropertyResponse,
    PropertyWithPolygonResponse,
    PropertyPhotoResponse,
    AdminBoundaryResponse,
    MercurialePriceResponse,
    AirbnbListingResponse,
)
from ..schemas.location import CheckInResponse
from ..utils.security import get_current_user
from ..utils.geospatial import (
    check_polygon_has_property,
    get_polygon_wkt,
    calculate_polygon_area,
    verify_photo_near_polygon
)

router = APIRouter(prefix="/properties", tags=["Properties"])
logger = logging.getLogger(__name__)

# Get upload directory from environment
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads/properties"))
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 10485760))  # 10MB


@router.get("", response_model=List[PropertyWithPolygonResponse])
async def get_properties(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    region_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all properties with optional filters.
    """
    query = db.query(Property).join(Polygon)
    
    if status_filter:
        query = query.filter(Property.status == status_filter)
    
    if region_filter:
        query = query.filter(Property.region == region_filter)
    
    # Only superusers can see all properties, regular users see their own
    if not current_user.is_superuser:
        query = query.filter(Property.agent_id == current_user.id)
    
    properties = query.offset(skip).limit(limit).all()
    
    result = []
    for prop in properties:
        polygon_data = {
            "id": prop.polygon.id,
            "immatriculation_number": prop.polygon.immatriculation_number,
            "osm_id": prop.polygon.osm_id,
            "area_sqm": prop.polygon.area_sqm,
            "perimeter": prop.polygon.perimeter,
            "building_tag": prop.polygon.building_tag,
            "landuse": prop.polygon.landuse,
            "name": prop.polygon.name,
            "wall_material": prop.polygon.wall_material,
            "commune": prop.polygon.commune,
            "department": prop.polygon.department,
            "region": prop.polygon.region,
            "geometry": get_polygon_wkt(db, str(prop.polygon.id)) or ""
        }
        
        prop_data = prop.__dict__.copy()
        prop_data.pop("_sa_instance_state", None)
        prop_data["immatriculation_number"] = prop.polygon.immatriculation_number
        prop_data["photos"] = prop.photos or []
        prop_data["polygon"] = polygon_data
        result.append(PropertyWithPolygonResponse(**prop_data))
    
    return result


@router.get("/{property_id}", response_model=PropertyWithPolygonResponse)
async def get_property(
    property_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific property by ID.
    """
    property_record = db.query(Property).filter(Property.id == property_id).first()
    
    if not property_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Property not found"
        )
    
    # Check permissions
    if not current_user.is_superuser and property_record.agent_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this property"
        )
    
    polygon_data = {
        "id": property_record.polygon.id,
        "immatriculation_number": property_record.polygon.immatriculation_number,
        "osm_id": property_record.polygon.osm_id,
        "area_sqm": property_record.polygon.area_sqm,
        "perimeter": property_record.polygon.perimeter,
        "building_tag": property_record.polygon.building_tag,
        "landuse": property_record.polygon.landuse,
        "name": property_record.polygon.name,
        "wall_material": property_record.polygon.wall_material,
        "commune": property_record.polygon.commune,
        "department": property_record.polygon.department,
        "region": property_record.polygon.region,
        "geometry": get_polygon_wkt(db, str(property_record.polygon.id)) or ""
    }
    
    prop_data = property_record.__dict__.copy()
    prop_data.pop("_sa_instance_state", None)
    prop_data["immatriculation_number"] = property_record.polygon.immatriculation_number
    prop_data["photos"] = property_record.photos or []
    prop_data["polygon"] = polygon_data
    
    return PropertyWithPolygonResponse(**prop_data)


@router.post("", response_model=PropertyResponse)
async def create_property(
    property_data: PropertyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new property record linked to a polygon.
    """
    # Check if polygon exists
    polygon = db.query(Polygon).filter(Polygon.id == property_data.polygon_id).first()
    
    if not polygon:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Polygon not found"
        )
    
    # Check if polygon already has a property
    if check_polygon_has_property(db, str(property_data.polygon_id)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This polygon already has an associated property"
        )
    
    # Create property
    db_property = Property(
        polygon_id=property_data.polygon_id,
        agent_id=current_user.id,
        owner_name=property_data.owner_name,
        owner_phone=property_data.owner_phone,
        owner_sex=property_data.owner_sex,
        address=property_data.address,
        city=property_data.city,
        region=property_data.region,
        building_type=property_data.building_type,
        is_storey_building=property_data.is_storey_building,
        floor_count=property_data.floor_count,
        room_count=property_data.room_count,
        construction_material=property_data.construction_material,
        estimated_area_sqm=property_data.estimated_area_sqm,
        verification_notes=property_data.verification_notes,
        visited_at=datetime.utcnow(),
        status="pending"
    )
    
    db.add(db_property)
    db.commit()
    db.refresh(db_property)
    
    logger.info(f"Property created for polygon {property_data.polygon_id} by user {current_user.username}")
    
    # Build response with immatriculation_number from polygon
    resp = db_property.__dict__.copy()
    resp.pop("_sa_instance_state", None)
    resp["immatriculation_number"] = polygon.immatriculation_number
    resp["photos"] = []
    return PropertyResponse(**resp)


@router.put("/{property_id}", response_model=PropertyResponse)
async def update_property(
    property_id: UUID,
    property_data: PropertyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update an existing property.
    """
    property_record = db.query(Property).filter(Property.id == property_id).first()
    
    if not property_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Property not found"
        )
    
    # Check permissions
    if not current_user.is_superuser and property_record.agent_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update this property"
        )
    
    # Update fields
    update_data = property_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(property_record, field, value)
    
    property_record.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(property_record)
    
    resp = property_record.__dict__.copy()
    resp.pop("_sa_instance_state", None)
    resp["immatriculation_number"] = property_record.polygon.immatriculation_number
    resp["photos"] = property_record.photos or []
    return PropertyResponse(**resp)


@router.delete("/{property_id}")
async def delete_property(
    property_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a property.
    """
    property_record = db.query(Property).filter(Property.id == property_id).first()
    
    if not property_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Property not found"
        )
    
    # Check permissions
    if not current_user.is_superuser and property_record.agent_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete this property"
        )
    
    db.delete(property_record)
    db.commit()
    
    return {"message": "Property deleted successfully"}


@router.post("/{property_id}/photos", response_model=List[PropertyPhotoResponse])
async def upload_property_photos(
    property_id: UUID,
    front_photo: UploadFile = File(...),
    side_photo: UploadFile = File(...),
    front_latitude: Optional[float] = Form(None),
    front_longitude: Optional[float] = Form(None),
    side_latitude: Optional[float] = Form(None),
    side_longitude: Optional[float] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload front and side photos of a property.
    """
    # Check if property exists
    property_record = db.query(Property).filter(Property.id == property_id).first()
    
    if not property_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Property not found"
        )
    
    # Check permissions
    if not current_user.is_superuser and property_record.agent_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to upload photos for this property"
        )
    
    # ── GPS verification: ensure photos were taken near the property polygon ──
    polygon_id_str = str(property_record.polygon_id)
    MAX_DISTANCE = 50.0  # metres tolerance

    if front_latitude is not None and front_longitude is not None:
        front_ok, front_dist = verify_photo_near_polygon(
            db, polygon_id_str, front_latitude, front_longitude, MAX_DISTANCE
        )
        if not front_ok:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Front photo GPS location is {front_dist:.0f}m from the property. "
                       f"Photos must be taken within {MAX_DISTANCE:.0f}m of the property. "
                       "Please retake the photo at the property site."
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Front photo is missing GPS coordinates. "
                   "Please capture the photo on-site using the camera."
        )

    if side_latitude is not None and side_longitude is not None:
        side_ok, side_dist = verify_photo_near_polygon(
            db, polygon_id_str, side_latitude, side_longitude, MAX_DISTANCE
        )
        if not side_ok:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Side photo GPS location is {side_dist:.0f}m from the property. "
                       f"Photos must be taken within {MAX_DISTANCE:.0f}m of the property. "
                       "Please retake the photo at the property site."
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Side photo is missing GPS coordinates. "
                   "Please capture the photo on-site using the camera."
        )
    
    # Create upload directory if it doesn't exist
    property_upload_dir = UPLOAD_DIR / str(property_id)
    property_upload_dir.mkdir(parents=True, exist_ok=True)
    
    uploaded_photos = []
    
    # Process front photo
    front_filename = f"front_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{front_photo.filename}"
    front_path = property_upload_dir / front_filename
    
    with open(front_path, "wb") as buffer:
        shutil.copyfileobj(front_photo.file, buffer)
    
    front_photo_record = PropertyPhoto(
        property_id=property_id,
        photo_type="front",
        file_path=str(front_path),
        file_size=front_path.stat().st_size,
        latitude=front_latitude,
        longitude=front_longitude
    )
    db.add(front_photo_record)
    uploaded_photos.append(front_photo_record)
    
    # Process side photo
    side_filename = f"side_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{side_photo.filename}"
    side_path = property_upload_dir / side_filename
    
    with open(side_path, "wb") as buffer:
        shutil.copyfileobj(side_photo.file, buffer)
    
    side_photo_record = PropertyPhoto(
        property_id=property_id,
        photo_type="side",
        file_path=str(side_path),
        file_size=side_path.stat().st_size,
        latitude=side_latitude,
        longitude=side_longitude
    )
    db.add(side_photo_record)
    uploaded_photos.append(side_photo_record)
    
    db.commit()
    db.refresh(uploaded_photos[0])
    db.refresh(uploaded_photos[1])
    
    logger.info(f"Photos uploaded for property {property_id} by user {current_user.username}")
    
    return uploaded_photos
