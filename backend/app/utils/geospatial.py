from sqlalchemy.orm import Session
from sqlalchemy import text
from shapely.geometry import Point, shape
from shapely.wkt import loads
from typing import List, Tuple, Optional
import logging

from ..models import Polygon, Property

logger = logging.getLogger(__name__)


def point_in_polygon(db: Session, latitude: float, longitude: float) -> Optional[Tuple[Polygon, float]]:
    """
    Find if a GPS point is inside any polygon using PostGIS.
    Returns the polygon and distance if found, None otherwise.
    """
    try:
        point_wkt = f"SRID=4326;POINT({longitude} {latitude})"
        
        query = text("""
            SELECT p.id, p.osm_id, p.immatriculation_number, p.area_sqm, p.perimeter,
                   p.building_tag, p.landuse, p.name, p.wall_material,
                   p.commune, p.department, p.region,
                   ST_Distance(
                       p.geometry::geography,
                       ST_GeomFromText(:point_wkt, 4326)::geography
                   ) as distance
            FROM polygons p
            WHERE ST_Contains(p.geometry, ST_GeomFromText(:point_wkt, 4326))
            ORDER BY distance
            LIMIT 1
        """)
        
        result = db.execute(query, {"point_wkt": point_wkt}).fetchone()
        
        if result:
            row = result._mapping
            polygon = db.query(Polygon).get(row["id"])
            distance = float(row["distance"])
            return (polygon, distance)
        
        return None
    except Exception as e:
        logger.error(f"Error in point_in_polygon: {e}")
        return None


def find_nearest_polygons(
    db: Session,
    latitude: float,
    longitude: float,
    radius_meters: float = 100.0,
    limit: int = 5
) -> List[Tuple[Polygon, float]]:
    """
    Find nearest polygons within a radius of the GPS point.
    Returns list of (polygon, distance) tuples sorted by distance.
    """
    try:
        point_wkt = f"SRID=4326;POINT({longitude} {latitude})"
        
        query = text("""
            SELECT p.id,
                   ST_Distance(
                       p.geometry::geography,
                       ST_GeomFromText(:point_wkt, 4326)::geography
                   ) as distance
            FROM polygons p
            WHERE ST_DWithin(
                p.geometry::geography,
                ST_GeomFromText(:point_wkt, 4326)::geography,
                :radius
            )
            ORDER BY distance
            LIMIT :limit
        """)
        
        results = db.execute(query, {
            "point_wkt": point_wkt,
            "radius": radius_meters,
            "limit": limit
        }).fetchall()
        
        polygons = []
        for result in results:
            row = result._mapping
            polygon = db.query(Polygon).get(row["id"])
            distance = float(row["distance"])
            polygons.append((polygon, distance))
        
        return polygons
    except Exception as e:
        logger.error(f"Error in find_nearest_polygons: {e}")
        return []


def check_polygon_has_property(db: Session, polygon_id: str) -> bool:
    """Check if a polygon already has an associated property."""
    try:
        property_count = db.query(Property).filter(Property.polygon_id == polygon_id).count()
        return property_count > 0
    except Exception as e:
        logger.error(f"Error checking polygon property: {e}")
        return False


def verify_photo_near_polygon(
    db: Session,
    polygon_id: str,
    latitude: float,
    longitude: float,
    max_distance_meters: float = 50.0
) -> Tuple[bool, float]:
    """
    Verify that a photo's GPS coordinates are within or near a specific polygon.
    Returns (is_valid, distance_in_meters).
    A photo is accepted if it was taken inside the polygon or within max_distance_meters.
    """
    try:
        point_wkt = f"SRID=4326;POINT({longitude} {latitude})"

        query = text("""
            SELECT
                ST_Contains(p.geometry, ST_GeomFromText(:point_wkt, 4326)) AS inside,
                ST_Distance(
                    p.geometry::geography,
                    ST_GeomFromText(:point_wkt, 4326)::geography
                ) AS distance
            FROM polygons p
            WHERE p.id = :polygon_id
        """)

        result = db.execute(query, {
            "point_wkt": point_wkt,
            "polygon_id": polygon_id
        }).fetchone()

        if not result:
            return (False, -1)

        row = result._mapping
        inside = bool(row["inside"])
        distance = float(row["distance"])

        return (inside or distance <= max_distance_meters, distance)
    except Exception as e:
        logger.error(f"Error in verify_photo_near_polygon: {e}")
        return (False, -1)


def calculate_polygon_area(db: Session, polygon_id: str) -> Optional[float]:
    """Calculate the area of a polygon in square meters."""
    try:
        query = text("""
            SELECT ST_Area(ST_Transform(geometry, 3857)) as area
            FROM polygons
            WHERE id = :polygon_id
        """)
        result = db.execute(query, {"polygon_id": polygon_id}).fetchone()
        
        if result:
            return float(result._mapping["area"])
        return None
    except Exception as e:
        logger.error(f"Error calculating polygon area: {e}")
        return None


def get_polygon_wkt(db: Session, polygon_id: str) -> Optional[str]:
    """Get the WKT representation of a polygon."""
    try:
        query = text("""
            SELECT ST_AsText(geometry) as wkt
            FROM polygons
            WHERE id = :polygon_id
        """)
        result = db.execute(query, {"polygon_id": polygon_id}).fetchone()
        
        if result:
            return result._mapping["wkt"]
        return None
    except Exception as e:
        logger.error(f"Error getting polygon WKT: {e}")
        return None
