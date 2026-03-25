"""
Comprehensive tests for ALL House Tracking API endpoints.

Runs against the real database (house_tracking on localhost).
Usage:
    cd backend
    pytest tests/test_endpoints.py -v
"""

import io
import pytest
from fastapi.testclient import TestClient
from uuid import UUID

from app.main import app

client = TestClient(app)

# ─── Credentials ────────────────────────────────────────────────────────────
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

# Unique test user for registration tests (timestamped to avoid collisions)
import time

_ts = int(time.time())
TEST_USER = f"testuser_{_ts}"
TEST_EMAIL = f"testuser_{_ts}@test.cm"
TEST_PASS = "TestPass123"


# ─── Helper: get auth token ─────────────────────────────────────────────────

def get_token(username: str = ADMIN_USER, password: str = ADMIN_PASS) -> str:
    """Login and return a Bearer token."""
    resp = client.post("/api/auth/login", json={
        "login": username,
        "password": password,
    })
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    return resp.json()["access_token"]


def auth_header(token: str = None) -> dict:
    """Return Authorization header dict."""
    if token is None:
        token = get_token()
    return {"Authorization": f"Bearer {token}"}


# ═════════════════════════════════════════════════════════════════════════════
# 1. Root & Health
# ═════════════════════════════════════════════════════════════════════════════

class TestRootAndHealth:
    def test_root(self):
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert "House Tracking API" in data["message"]
        assert "version" in data
        assert "docs" in data

    def test_health(self):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"


# ═════════════════════════════════════════════════════════════════════════════
# 2. Authentication
# ═════════════════════════════════════════════════════════════════════════════

class TestAuth:
    # ── Register ────────────────────────────────────────────────────────────

    def test_register_success(self):
        resp = client.post("/api/auth/register", json={
            "username": TEST_USER,
            "email": TEST_EMAIL,
            "password": TEST_PASS,
            "full_name": "Test User",
            "phone": "+237600000000",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == TEST_USER
        assert data["email"] == TEST_EMAIL
        assert data["is_active"] is True
        assert data["is_superuser"] is False
        assert "id" in data

    def test_register_duplicate_username(self):
        resp = client.post("/api/auth/register", json={
            "username": ADMIN_USER,
            "email": "unique@test.cm",
            "password": "somepass",
        })
        assert resp.status_code == 400
        assert "Username already registered" in resp.json()["detail"]

    def test_register_duplicate_email(self):
        resp = client.post("/api/auth/register", json={
            "username": f"unique_{_ts}",
            "email": "admin@irscameroon.gov.cm",
            "password": "somepass",
        })
        assert resp.status_code == 400
        assert "Email already registered" in resp.json()["detail"]

    def test_register_short_password(self):
        resp = client.post("/api/auth/register", json={
            "username": f"short_{_ts}",
            "email": f"short_{_ts}@test.cm",
            "password": "ab",
        })
        assert resp.status_code == 422  # validation error

    def test_register_missing_fields(self):
        resp = client.post("/api/auth/register", json={})
        assert resp.status_code == 422

    # ── Login ───────────────────────────────────────────────────────────────

    def test_login_success(self):
        resp = client.post("/api/auth/login", json={
            "login": ADMIN_USER,
            "password": ADMIN_PASS,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == ADMIN_USER

    def test_login_wrong_password(self):
        resp = client.post("/api/auth/login", json={
            "login": ADMIN_USER,
            "password": "wrongpassword",
        })
        assert resp.status_code == 401
        assert "Incorrect" in resp.json()["detail"]

    def test_login_unknown_user(self):
        resp = client.post("/api/auth/login", json={
            "login": "nonexistent_user_xyz",
            "password": "whatever",
        })
        assert resp.status_code == 401

    # ── Get /me ─────────────────────────────────────────────────────────────

    def test_get_me_authenticated(self):
        resp = client.get("/api/auth/me", headers=auth_header())
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == ADMIN_USER
        assert "id" in data
        assert "email" in data

    def test_get_me_no_token(self):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401

    def test_get_me_bad_token(self):
        resp = client.get("/api/auth/me", headers={"Authorization": "Bearer invalidtoken"})
        assert resp.status_code == 401

    # ── Refresh ─────────────────────────────────────────────────────────────

    def test_refresh_token(self):
        # Login first
        login_resp = client.post("/api/auth/login", json={
            "login": ADMIN_USER,
            "password": ADMIN_PASS,
        })
        refresh_tok = login_resp.json()["refresh_token"]

        resp = client.post("/api/auth/refresh", params={"refresh_token": refresh_tok})
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_refresh_invalid_token(self):
        resp = client.post("/api/auth/refresh", params={"refresh_token": "garbage"})
        assert resp.status_code == 401

    def test_refresh_with_access_token_rejected(self):
        """An access token should not be usable as a refresh token."""
        token = get_token()
        resp = client.post("/api/auth/refresh", params={"refresh_token": token})
        assert resp.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# 3. Location & GPS
# ═════════════════════════════════════════════════════════════════════════════

class TestLocation:
    def test_checkin_requires_auth(self):
        resp = client.post("/api/location/check-in", json={
            "latitude": 3.87,
            "longitude": 11.52,
        })
        assert resp.status_code == 401

    def test_checkin_no_match(self):
        """Check-in in the middle of the ocean → no match."""
        resp = client.post("/api/location/check-in", json={
            "latitude": 0.0,
            "longitude": 0.0,
            "altitude": 0,
            "accuracy": 5,
        }, headers=auth_header())
        assert resp.status_code == 200
        data = resp.json()
        assert data["matched"] is False
        assert "message" in data

    def test_checkin_validation(self):
        """Invalid latitude should fail validation."""
        resp = client.post("/api/location/check-in", json={
            "latitude": 999,
            "longitude": 11.52,
        }, headers=auth_header())
        assert resp.status_code == 422

    def test_nearby_polygons_requires_auth(self):
        resp = client.get("/api/location/nearby-polygons", params={
            "latitude": 3.87,
            "longitude": 11.52,
        })
        assert resp.status_code == 401

    def test_nearby_polygons_empty_area(self):
        """Ocean coordinates → empty result."""
        resp = client.get("/api/location/nearby-polygons", params={
            "latitude": 0.0,
            "longitude": 0.0,
            "radius": 100,
            "limit": 5,
        }, headers=auth_header())
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 0
        assert data["polygons"] == []

    def test_nearby_polygons_cameroon(self):
        """Yaoundé area should return some polygons (real data)."""
        resp = client.get("/api/location/nearby-polygons", params={
            "latitude": 3.87,
            "longitude": 11.52,
            "radius": 500,
            "limit": 5,
        }, headers=auth_header())
        assert resp.status_code == 200
        data = resp.json()
        # Data exists in Yaoundé so count may be > 0
        assert "polygons" in data
        assert isinstance(data["count"], int)

    def test_log_gps(self):
        resp = client.post("/api/location/log", json={
            "latitude": 3.87,
            "longitude": 11.52,
            "altitude": 750,
            "accuracy": 5.0,
        }, headers=auth_header())
        assert resp.status_code == 200
        data = resp.json()
        assert "id" in data
        assert data["latitude"] == 3.87
        assert data["longitude"] == 11.52

    def test_log_gps_requires_auth(self):
        resp = client.post("/api/location/log", json={
            "latitude": 3.87,
            "longitude": 11.52,
        })
        assert resp.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# 4. Properties (CRUD)
# ═════════════════════════════════════════════════════════════════════════════

class TestProperties:
    """Tests for property CRUD operations.

    We grab a real polygon_id from the database to create a test property,
    then update, list, read, and delete it.
    """

    @pytest.fixture(autouse=True)
    def setup(self):
        self.headers = auth_header()

    # Helper: find a polygon that has NO property yet
    def _find_free_polygon_id(self) -> str | None:
        """Find a polygon without an associated property via nearby-polygons endpoint."""
        from app.database import SessionLocal
        from sqlalchemy import text

        db = SessionLocal()
        try:
            row = db.execute(text("""
                SELECT p.id::text
                FROM polygons p
                LEFT JOIN properties pr ON pr.polygon_id = p.id
                WHERE pr.id IS NULL
                LIMIT 1
            """)).fetchone()
            return row[0] if row else None
        finally:
            db.close()

    def test_list_properties(self):
        resp = client.get("/api/properties", headers=self.headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_list_properties_requires_auth(self):
        resp = client.get("/api/properties")
        assert resp.status_code == 401

    def test_create_property(self):
        polygon_id = self._find_free_polygon_id()
        if polygon_id is None:
            pytest.skip("No free polygon available")

        resp = client.post("/api/properties", json={
            "polygon_id": polygon_id,
            "owner_name": "Test Owner",
            "owner_phone": "+237699999999",
            "owner_sex": "Male",
            "address": "123 Test Street",
            "city": "Yaoundé",
            "region": "Centre",
            "building_type": "Residential",
            "is_storey_building": False,
            "floor_count": 1,
            "room_count": 3,
            "construction_material": "Concrete",
            "estimated_area_sqm": 120.0,
            "verification_notes": "Test property",
        }, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["owner_name"] == "Test Owner"
        assert data["status"] == "pending"
        assert data["polygon_id"] == polygon_id

        # Store for later tests
        self.__class__._created_id = data["id"]
        self.__class__._polygon_id = polygon_id

    def test_get_property_by_id(self):
        prop_id = getattr(self.__class__, "_created_id", None)
        if prop_id is None:
            pytest.skip("No property created in prior test")

        resp = client.get(f"/api/properties/{prop_id}", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == prop_id
        assert "polygon" in data

    def test_get_property_not_found(self):
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = client.get(f"/api/properties/{fake_id}", headers=self.headers)
        assert resp.status_code == 404

    def test_update_property(self):
        prop_id = getattr(self.__class__, "_created_id", None)
        if prop_id is None:
            pytest.skip("No property created in prior test")

        resp = client.put(f"/api/properties/{prop_id}", json={
            "owner_name": "Updated Owner",
            "room_count": 5,
        }, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["owner_name"] == "Updated Owner"
        assert data["room_count"] == 5

    def test_create_duplicate_polygon_property(self):
        polygon_id = getattr(self.__class__, "_polygon_id", None)
        if polygon_id is None:
            pytest.skip("No polygon used in prior test")

        resp = client.post("/api/properties", json={
            "polygon_id": polygon_id,
            "owner_name": "Duplicate",
        }, headers=self.headers)
        assert resp.status_code == 400
        assert "already has an associated property" in resp.json()["detail"]

    def test_create_property_polygon_not_found(self):
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = client.post("/api/properties", json={
            "polygon_id": fake_id,
            "owner_name": "Nobody",
        }, headers=self.headers)
        assert resp.status_code == 404

    def test_create_property_invalid_building_type(self):
        polygon_id = self._find_free_polygon_id()
        if polygon_id is None:
            pytest.skip("No free polygon available")

        resp = client.post("/api/properties", json={
            "polygon_id": polygon_id,
            "building_type": "InvalidType",
        }, headers=self.headers)
        assert resp.status_code == 422

    def test_upload_photos_missing_gps(self):
        prop_id = getattr(self.__class__, "_created_id", None)
        if prop_id is None:
            pytest.skip("No property created in prior test")

        front = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
        side = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

        resp = client.post(
            f"/api/properties/{prop_id}/photos",
            files={
                "front_photo": ("front.png", front, "image/png"),
                "side_photo": ("side.png", side, "image/png"),
            },
            headers=self.headers,
        )
        # Should fail because GPS coordinates are missing
        assert resp.status_code == 400
        assert "GPS" in resp.json()["detail"]

    def test_upload_photos_too_far(self):
        prop_id = getattr(self.__class__, "_created_id", None)
        if prop_id is None:
            pytest.skip("No property created in prior test")

        front = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
        side = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

        # GPS coordinates in the ocean — far from any polygon
        resp = client.post(
            f"/api/properties/{prop_id}/photos",
            files={
                "front_photo": ("front.png", front, "image/png"),
                "side_photo": ("side.png", side, "image/png"),
            },
            data={
                "front_latitude": "0.0",
                "front_longitude": "0.0",
                "side_latitude": "0.0",
                "side_longitude": "0.0",
            },
            headers=self.headers,
        )
        assert resp.status_code == 400

    def test_delete_property(self):
        prop_id = getattr(self.__class__, "_created_id", None)
        if prop_id is None:
            pytest.skip("No property created in prior test")

        resp = client.delete(f"/api/properties/{prop_id}", headers=self.headers)
        assert resp.status_code == 200
        assert "deleted" in resp.json()["message"].lower()

        # Confirm it's gone
        resp2 = client.get(f"/api/properties/{prop_id}", headers=self.headers)
        assert resp2.status_code == 404

    def test_delete_property_not_found(self):
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = client.delete(f"/api/properties/{fake_id}", headers=self.headers)
        assert resp.status_code == 404


# ═════════════════════════════════════════════════════════════════════════════
# 5. Reference Data (/api/data)
# ═════════════════════════════════════════════════════════════════════════════

class TestReferenceData:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.headers = auth_header()

    # ── Stats ───────────────────────────────────────────────────────────────

    def test_stats(self):
        resp = client.get("/api/data/stats", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "polygons_total" in data
        assert "admin_boundaries" in data
        assert "mercuriale_prices" in data
        assert "airbnb_total" in data
        assert data["polygons_total"] > 0  # real data seeded

    def test_stats_requires_auth(self):
        resp = client.get("/api/data/stats")
        assert resp.status_code == 401

    # ── Admin Boundaries ────────────────────────────────────────────────────

    def test_admin_boundaries_all(self):
        resp = client.get("/api/data/admin-boundaries", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_admin_boundaries_filter_region(self):
        resp = client.get("/api/data/admin-boundaries", params={
            "boundary_type": "REGION",
        }, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) > 0
        for item in data:
            assert item["boundary_type"] == "REGION"

    def test_admin_boundaries_filter_invalid_type(self):
        resp = client.get("/api/data/admin-boundaries", params={
            "boundary_type": "INVALID",
        }, headers=self.headers)
        assert resp.status_code == 422

    def test_regions(self):
        resp = client.get("/api/data/regions", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0
        # Cameroon has 10 regions
        for r in data:
            assert r["boundary_type"] == "REGION"

    def test_departments_for_region(self):
        # First get a region code
        regions = client.get("/api/data/regions", headers=self.headers).json()
        if not regions:
            pytest.skip("No regions in database")

        region_code = regions[0]["code"]
        resp = client.get(f"/api/data/departments/{region_code}", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        for dept in data:
            assert dept["boundary_type"] == "DEPARTMENT"
            assert dept["parent_code"] == region_code

    def test_communes_for_department(self):
        # Get a department code
        regions = client.get("/api/data/regions", headers=self.headers).json()
        if not regions:
            pytest.skip("No regions in database")
        region_code = regions[0]["code"]
        depts = client.get(f"/api/data/departments/{region_code}", headers=self.headers).json()
        if not depts:
            pytest.skip("No departments for first region")

        dept_code = depts[0]["code"]
        resp = client.get(f"/api/data/communes/{dept_code}", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        for comm in data:
            assert comm["boundary_type"] == "COMMUNE"
            assert comm["parent_code"] == dept_code

    # ── Mercuriale Prices ───────────────────────────────────────────────────

    def test_mercuriale_all(self):
        resp = client.get("/api/data/mercuriale", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_mercuriale_filter_region(self):
        # Get a known region from the data
        all_prices = client.get("/api/data/mercuriale", headers=self.headers).json()
        if not all_prices:
            pytest.skip("No mercuriale prices")

        region = all_prices[0]["region"]
        resp = client.get("/api/data/mercuriale", params={"region": region}, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) > 0
        for p in data:
            assert p["region"] == region

    def test_mercuriale_lookup(self):
        # Get a commune name from mercuriale data
        all_prices = client.get("/api/data/mercuriale", headers=self.headers).json()
        if not all_prices:
            pytest.skip("No mercuriale prices")

        commune_name = all_prices[0]["arrondissement"]
        resp = client.get("/api/data/mercuriale/lookup", params={
            "commune": commune_name,
        }, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "prix_m2_fcfa" in data
        assert data["prix_m2_fcfa"] > 0

    def test_mercuriale_lookup_with_area(self):
        all_prices = client.get("/api/data/mercuriale", headers=self.headers).json()
        if not all_prices:
            pytest.skip("No mercuriale prices")

        commune_name = all_prices[0]["arrondissement"]
        resp = client.get("/api/data/mercuriale/lookup", params={
            "commune": commune_name,
            "area_sqm": 200,
        }, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "estimated_annual_tax" in data
        assert data["estimated_annual_tax"] > 0
        assert data["area_sqm"] == 200

    def test_mercuriale_lookup_not_found(self):
        resp = client.get("/api/data/mercuriale/lookup", params={
            "commune": "NonExistentCommune12345",
        }, headers=self.headers)
        assert resp.status_code == 404

    # ── Airbnb Listings ─────────────────────────────────────────────────────

    def test_airbnb_all(self):
        resp = client.get("/api/data/airbnb", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)

    def test_airbnb_matched_only(self):
        resp = client.get("/api/data/airbnb", params={
            "matched_only": True,
        }, headers=self.headers)
        assert resp.status_code == 200

    def test_airbnb_pagination(self):
        resp = client.get("/api/data/airbnb", params={
            "skip": 0,
            "limit": 5,
        }, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) <= 5

    def test_airbnb_by_polygon_not_found(self):
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = client.get(f"/api/data/airbnb/by-polygon/{fake_id}", headers=self.headers)
        assert resp.status_code == 200
        assert resp.json() is None

    def test_airbnb_requires_auth(self):
        resp = client.get("/api/data/airbnb")
        assert resp.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# 6. Permission / Authorization edge cases
# ═════════════════════════════════════════════════════════════════════════════

class TestPermissions:
    def test_regular_user_cannot_see_admin_properties(self):
        """A regular user should only see their own properties, not admin's."""
        # Login as the test user created earlier
        try:
            token = get_token(TEST_USER, TEST_PASS)
        except AssertionError:
            pytest.skip("Test user was not created")

        resp = client.get("/api/properties", headers=auth_header(token))
        assert resp.status_code == 200
        data = resp.json()
        # Test user has no properties — list should be empty
        assert data == []

    def test_refresh_token_cannot_access_protected_endpoint(self):
        """Using a refresh token as an access token should fail."""
        login_resp = client.post("/api/auth/login", json={
            "login": ADMIN_USER,
            "password": ADMIN_PASS,
        })
        refresh_tok = login_resp.json()["refresh_token"]

        resp = client.get("/api/auth/me", headers={
            "Authorization": f"Bearer {refresh_tok}",
        })
        assert resp.status_code == 401


# ═════════════════════════════════════════════════════════════════════════════
# 7. Cleanup — remove test user (runs last due to name ordering)
# ═════════════════════════════════════════════════════════════════════════════

class TestZCleanup:
    def test_cleanup_test_user(self):
        """Remove the test user created during registration tests."""
        from app.database import SessionLocal
        from app.models import User

        db = SessionLocal()
        try:
            user = db.query(User).filter(User.username == TEST_USER).first()
            if user:
                db.delete(user)
                db.commit()
        finally:
            db.close()
