from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from uuid import UUID


class GPSLocation(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    altitude: Optional[float] = None
    accuracy: Optional[float] = Field(None, gt=0)


class CheckInRequest(GPSLocation):
    property_data: Optional[dict] = None


class CheckInResponse(BaseModel):
    matched: bool
    polygon_id: Optional[UUID] = None
    immatriculation_number: Optional[str] = None
    distance_meters: Optional[float] = None
    message: str


class NearbyPolygon(BaseModel):
    id: UUID
    immatriculation_number: str
    distance_meters: float
    geometry: str  # WKT representation


class NearbyPolygonsResponse(BaseModel):
    latitude: float
    longitude: float
    polygons: List[NearbyPolygon]
    count: int


class GPSLogCreate(GPSLocation):
    property_id: Optional[UUID] = None


class GPSLogResponse(GPSLocation):
    id: UUID
    user_id: UUID
    timestamp: datetime
    property_id: Optional[UUID] = None

    class Config:
        from_attributes = True
