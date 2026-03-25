from sqlalchemy import Column, Integer, BigInteger, String, Float, Boolean, DateTime, ForeignKey, Text, Numeric
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
from datetime import datetime
import uuid

from ..database import Base


class User(Base):
    """User model for IRS Cameroon field agents."""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    properties = relationship("Property", back_populates="agent")
    gps_logs = relationship("GPSLog", back_populates="user")


# ---------------------------------------------------------------------------
# Administrative boundaries (from cmr_admin3 — regions/departments/communes)
# ---------------------------------------------------------------------------

class AdminBoundary(Base):
    """Administrative boundary for Cameroon (region, department, commune)."""
    __tablename__ = "admin_boundaries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    boundary_type = Column(String(20), nullable=False, index=True)  # REGION, DEPARTMENT, COMMUNE
    name = Column(String(150), nullable=False)
    code = Column(String(20), nullable=True, unique=True, index=True)  # e.g. CM01, CM0101, CM010101
    parent_code = Column(String(20), nullable=True, index=True)
    # Extra fields from cmr_admin3
    center_lat = Column(Float, nullable=True)
    center_lon = Column(Float, nullable=True)
    area_sqkm = Column(Float, nullable=True)
    geometry = Column(Geometry("MULTIPOLYGON", srid=4326), nullable=True)


# ---------------------------------------------------------------------------
# Mercuriale (official land prices by arrondissement)
# ---------------------------------------------------------------------------

class MercurialePrice(Base):
    """Official minimum land price per m² by location (Mercuriale SPM foncier)."""
    __tablename__ = "mercuriale_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    region = Column(String(100), nullable=False, index=True)
    departement = Column(String(100), nullable=False)
    arrondissement = Column(String(150), nullable=False)
    prix_m2_fcfa = Column(Numeric(12, 2), nullable=False)


# ---------------------------------------------------------------------------
# OSM building polygons (from bck_houses_immat)
# ---------------------------------------------------------------------------

class Polygon(Base):
    """OSM house polygon with immatriculation number."""
    __tablename__ = "polygons"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    osm_id = Column(BigInteger, nullable=True, index=True)
    immatriculation_number = Column(String(50), unique=True, nullable=False, index=True)
    geometry = Column(Geometry("POLYGON", srid=4326))
    area_sqm = Column(Float, nullable=True)
    perimeter = Column(Float, nullable=True)
    building_tag = Column(String(50), nullable=True)   # e.g. 'yes', 'residential'
    landuse = Column(String(50), nullable=True)         # e.g. 'residential'
    name = Column(String(200), nullable=True)
    wall_material = Column(String(100), nullable=True)
    source = Column(String(100), default="osm")
    # Admin location (filled by spatial join during seeding)
    commune = Column(String(150), nullable=True)
    department = Column(String(150), nullable=True)
    region = Column(String(150), nullable=True)
    imported_at = Column(DateTime, default=datetime.utcnow)

    property = relationship("Property", back_populates="polygon", uselist=False)
    airbnb_match = relationship("AirbnbListing", back_populates="matched_polygon", uselist=False)


# ---------------------------------------------------------------------------
# Airbnb listings (from airbnb_data + air_bnb_match_logement_id.csv)
# ---------------------------------------------------------------------------

class AirbnbListing(Base):
    """Airbnb scraped listing matched to OSM buildings."""
    __tablename__ = "airbnb_listings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    airbnb_id = Column(String(50), nullable=True, index=True)
    title = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    url = Column(Text, nullable=True)
    price = Column(String(100), nullable=True)
    rating = Column(String(20), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    thumbnail_url = Column(Text, nullable=True)
    raw_json = Column(JSONB, nullable=True)
    geometry = Column(Geometry("POINT", srid=4326), nullable=True)
    # Match fields (from air_bnb_match_logement_id.csv)
    matched_osm_id = Column(BigInteger, nullable=True)
    matched_immatriculation = Column(String(50), nullable=True)
    matched_polygon_id = Column(UUID(as_uuid=True), ForeignKey("polygons.id"), nullable=True)
    # Admin location
    commune = Column(String(150), nullable=True)
    department = Column(String(150), nullable=True)
    region = Column(String(150), nullable=True)

    matched_polygon = relationship("Polygon", back_populates="airbnb_match")


# ---------------------------------------------------------------------------
# Property (field-agent data entry, linked to polygon)
# ---------------------------------------------------------------------------

class Property(Base):
    """Property information linked to a polygon."""
    __tablename__ = "properties"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    polygon_id = Column(UUID(as_uuid=True), ForeignKey("polygons.id"), unique=True, nullable=False)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Owner information
    owner_name = Column(String(100), nullable=True)
    owner_phone = Column(String(20), nullable=True)
    owner_sex = Column(String(10), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    region = Column(String(100), nullable=True)

    # Property characteristics
    building_type = Column(String(50), nullable=True)
    is_storey_building = Column(Boolean, default=False)
    floor_count = Column(Integer, nullable=True)
    room_count = Column(Integer, nullable=True)
    construction_material = Column(String(100), nullable=True)
    estimated_area_sqm = Column(Float, nullable=True)

    # Tax info (computed from mercuriale)
    tax_base_price_m2 = Column(Numeric(12, 2), nullable=True)
    annual_tax_amount = Column(Numeric(14, 2), nullable=True)

    # Status
    is_verified = Column(Boolean, default=False)
    verification_notes = Column(Text, nullable=True)
    status = Column(String(20), default="pending")

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    visited_at = Column(DateTime, nullable=True)

    # Relationships
    polygon = relationship("Polygon", back_populates="property")
    agent = relationship("User", back_populates="properties")
    photos = relationship("PropertyPhoto", back_populates="property", cascade="all, delete-orphan")


class PropertyPhoto(Base):
    """Photos of properties (front and side views)."""
    __tablename__ = "property_photos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    property_id = Column(UUID(as_uuid=True), ForeignKey("properties.id"), nullable=False)
    photo_type = Column(String(20), nullable=False)
    file_path = Column(String(255), nullable=False)
    file_size = Column(Integer, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    property = relationship("Property", back_populates="photos")


class GPSLog(Base):
    """GPS tracking history for field agents."""
    __tablename__ = "gps_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    altitude = Column(Float, nullable=True)
    accuracy = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    property_id = Column(UUID(as_uuid=True), ForeignKey("properties.id"), nullable=True)

    user = relationship("User", back_populates="gps_logs")
    property = relationship("Property", backref="gps_logs")
