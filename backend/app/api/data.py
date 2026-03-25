from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional

from ..database import get_db
from ..models import AdminBoundary, MercurialePrice, AirbnbListing, Polygon, User
from ..schemas.property import (
    AdminBoundaryResponse,
    MercurialePriceResponse,
    AirbnbListingResponse,
)
from ..utils.security import get_current_user

router = APIRouter(prefix="/data", tags=["Reference Data"])


# ---- Admin Boundaries ----

@router.get("/admin-boundaries", response_model=List[AdminBoundaryResponse])
async def get_admin_boundaries(
    boundary_type: Optional[str] = Query(None, pattern="^(REGION|DEPARTMENT|COMMUNE)$"),
    parent_code: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List admin boundaries. Filter by type and/or parent_code."""
    query = db.query(AdminBoundary)
    if boundary_type:
        query = query.filter(AdminBoundary.boundary_type == boundary_type)
    if parent_code:
        query = query.filter(AdminBoundary.parent_code == parent_code)
    return query.order_by(AdminBoundary.name).all()


@router.get("/regions", response_model=List[AdminBoundaryResponse])
async def get_regions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all Cameroon regions."""
    return (
        db.query(AdminBoundary)
        .filter(AdminBoundary.boundary_type == "REGION")
        .order_by(AdminBoundary.name)
        .all()
    )


@router.get("/departments/{region_code}", response_model=List[AdminBoundaryResponse])
async def get_departments(
    region_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List departments for a region."""
    return (
        db.query(AdminBoundary)
        .filter(AdminBoundary.boundary_type == "DEPARTMENT", AdminBoundary.parent_code == region_code)
        .order_by(AdminBoundary.name)
        .all()
    )


@router.get("/communes/{department_code}", response_model=List[AdminBoundaryResponse])
async def get_communes(
    department_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List communes for a department."""
    return (
        db.query(AdminBoundary)
        .filter(AdminBoundary.boundary_type == "COMMUNE", AdminBoundary.parent_code == department_code)
        .order_by(AdminBoundary.name)
        .all()
    )


# ---- Mercuriale Prices ----

@router.get("/mercuriale", response_model=List[MercurialePriceResponse])
async def get_mercuriale_prices(
    region: Optional[str] = None,
    departement: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get mercuriale land prices. Filter by region and/or departement."""
    query = db.query(MercurialePrice)
    if region:
        query = query.filter(MercurialePrice.region == region)
    if departement:
        query = query.filter(MercurialePrice.departement == departement)
    return query.order_by(MercurialePrice.region, MercurialePrice.departement).all()


@router.get("/mercuriale/lookup")
async def lookup_mercuriale_price(
    commune: str = Query(..., description="Commune name to look up price for"),
    area_sqm: Optional[float] = Query(None, gt=0, description="Area in sqm to calculate tax"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Look up mercuriale price for a commune and optionally compute tax estimate."""
    price = (
        db.query(MercurialePrice)
        .filter(MercurialePrice.arrondissement.ilike(f"%{commune}%"))
        .first()
    )
    if not price:
        raise HTTPException(status_code=404, detail="No mercuriale price found for this commune")

    result = {
        "region": price.region,
        "departement": price.departement,
        "arrondissement": price.arrondissement,
        "prix_m2_fcfa": float(price.prix_m2_fcfa),
    }
    if area_sqm:
        # residential redevance rate = 25%
        redevance_rate = 0.25
        result["estimated_annual_tax"] = round(float(price.prix_m2_fcfa) * area_sqm * redevance_rate, 2)
        result["area_sqm"] = area_sqm
    return result


# ---- Airbnb Listings ----

@router.get("/airbnb", response_model=List[AirbnbListingResponse])
async def get_airbnb_listings(
    matched_only: bool = False,
    commune: Optional[str] = None,
    region: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List Airbnb listings. Filter by match status, commune, or region."""
    query = db.query(AirbnbListing)
    if matched_only:
        query = query.filter(AirbnbListing.matched_polygon_id.isnot(None))
    if commune:
        query = query.filter(AirbnbListing.commune == commune)
    if region:
        query = query.filter(AirbnbListing.region == region)
    return query.offset(skip).limit(limit).all()


@router.get("/airbnb/by-polygon/{polygon_id}", response_model=Optional[AirbnbListingResponse])
async def get_airbnb_for_polygon(
    polygon_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get the Airbnb listing matched to a specific polygon."""
    listing = (
        db.query(AirbnbListing)
        .filter(AirbnbListing.matched_polygon_id == polygon_id)
        .first()
    )
    return listing


# ---- Stats ----

@router.get("/stats")
async def get_data_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Overview statistics of all seeded data."""
    return {
        "polygons_total": db.query(Polygon).count(),
        "polygons_with_location": db.query(Polygon).filter(Polygon.commune.isnot(None)).count(),
        "admin_boundaries": db.query(AdminBoundary).count(),
        "mercuriale_prices": db.query(MercurialePrice).count(),
        "airbnb_total": db.query(AirbnbListing).count(),
        "airbnb_matched": db.query(AirbnbListing).filter(AirbnbListing.matched_polygon_id.isnot(None)).count(),
    }
