from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from decimal import Decimal


class PropertyBase(BaseModel):
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    owner_sex: Optional[str] = Field(None, pattern="^(Male|Female|Other)$")
    address: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    building_type: Optional[str] = Field(None, pattern="^(Residential|Commercial|Mixed)$")
    is_storey_building: Optional[bool] = False
    floor_count: Optional[int] = Field(None, ge=1)
    room_count: Optional[int] = Field(None, ge=1)
    construction_material: Optional[str] = None
    estimated_area_sqm: Optional[float] = Field(None, gt=0)
    verification_notes: Optional[str] = None


class PropertyCreate(PropertyBase):
    polygon_id: UUID


class PropertyUpdate(BaseModel):
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    owner_sex: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    building_type: Optional[str] = None
    is_storey_building: Optional[bool] = None
    floor_count: Optional[int] = None
    room_count: Optional[int] = None
    construction_material: Optional[str] = None
    estimated_area_sqm: Optional[float] = None
    verification_notes: Optional[str] = None
    is_verified: Optional[bool] = None
    status: Optional[str] = None


class PropertyPhotoBase(BaseModel):
    photo_type: str = Field(..., pattern="^(front|side)$")
    file_path: str
    file_size: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class PropertyPhotoResponse(PropertyPhotoBase):
    id: UUID
    property_id: UUID
    uploaded_at: datetime

    class Config:
        from_attributes = True


class PropertyResponse(PropertyBase):
    id: UUID
    polygon_id: UUID
    agent_id: UUID
    immatriculation_number: str
    is_verified: bool
    status: str
    tax_base_price_m2: Optional[float] = None
    annual_tax_amount: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    visited_at: Optional[datetime] = None
    photos: Optional[List[PropertyPhotoResponse]] = []

    class Config:
        from_attributes = True


class PolygonBase(BaseModel):
    immatriculation_number: str
    osm_id: Optional[int] = None
    area_sqm: Optional[float] = None
    perimeter: Optional[float] = None
    building_tag: Optional[str] = None
    landuse: Optional[str] = None
    name: Optional[str] = None
    wall_material: Optional[str] = None
    commune: Optional[str] = None
    department: Optional[str] = None
    region: Optional[str] = None


class PolygonResponse(PolygonBase):
    id: UUID
    geometry: str  # WKT representation

    class Config:
        from_attributes = True


class PropertyWithPolygonResponse(PropertyResponse):
    polygon: PolygonResponse


# ---- Admin boundary schemas ----

class AdminBoundaryResponse(BaseModel):
    id: int
    boundary_type: str
    name: str
    code: Optional[str] = None
    parent_code: Optional[str] = None
    center_lat: Optional[float] = None
    center_lon: Optional[float] = None
    area_sqkm: Optional[float] = None

    class Config:
        from_attributes = True


# ---- Mercuriale schemas ----

class MercurialePriceResponse(BaseModel):
    id: int
    region: str
    departement: str
    arrondissement: str
    prix_m2_fcfa: float

    class Config:
        from_attributes = True


# ---- Airbnb listing schemas ----

class AirbnbListingResponse(BaseModel):
    id: int
    airbnb_id: Optional[str] = None
    title: Optional[str] = None
    url: Optional[str] = None
    price: Optional[str] = None
    rating: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    thumbnail_url: Optional[str] = None
    matched_osm_id: Optional[int] = None
    matched_immatriculation: Optional[str] = None
    commune: Optional[str] = None
    department: Optional[str] = None
    region: Optional[str] = None

    class Config:
        from_attributes = True
