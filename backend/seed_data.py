"""
Seed script for House Tracking — imports REAL data from F:\\ drive files.

Data sources:
  F:\\bck_houses_immat           — 3.8M OSM building polygons (tab-separated, SRID 3857)
  F:\\bckup_cmr_admin3           — 360 communes (pg_dump binary, restored via psql)
  F:\\airbnb_data                — 809 Airbnb listings (headerless CSV with WKB point)
  F:\\air_bnb_match_logement_id.csv — 795 Airbnb→OSM matches
  F:\\mercuriale_spm_foncier.json   — Official land prices

Usage:
    cd backend
    python seed_data.py                   # seed everything
    python seed_data.py --step mercuriale # run one step only
"""

import csv
import json
import struct
import sys
import uuid
from datetime import datetime

from sqlalchemy import text
from app.database import engine, SessionLocal

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
HOUSES_FILE = r"F:\bck_houses_immat"
AIRBNB_FILE = r"F:\airbnb_data"
AIRBNB_MATCH_FILE = r"F:\air_bnb_match_logement_id.csv"
MERCURIALE_FILE = r"F:\mercuriale_spm_foncier.json"
ADMIN3_DUMP = r"F:\bckup_cmr_admin3"

BATCH_SIZE = 5000  # rows per INSERT batch for houses

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse_wkb_point(hex_str: str):
    """Parse a WKB/EWKB hex string for a POINT and return (lon, lat).
    Handles both standard WKB (no SRID) and EWKB (with SRID flag)."""
    raw = bytes.fromhex(hex_str)
    offset = 0
    byte_order = raw[offset]; offset += 1
    fmt = '<' if byte_order == 1 else '>'
    wkb_type = struct.unpack(f'{fmt}I', raw[offset:offset+4])[0]; offset += 4
    # If SRID flag is set (0x20000000), skip 4-byte SRID
    if wkb_type & 0x20000000:
        offset += 4  # skip SRID
    lon, lat = struct.unpack(f'{fmt}dd', raw[offset:offset+16])
    return lon, lat


# ===== STEP 1: Mercuriale ===================================================

def seed_mercuriale():
    print("\n=== STEP 1: Mercuriale prices ===")
    with open(MERCURIALE_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    rows = data.get("prix_minima_residentiel", [])
    print(f"  Found {len(rows)} price entries")

    with engine.connect() as conn:
        conn.execute(text("TRUNCATE mercuriale_prices RESTART IDENTITY CASCADE"))
        for r in rows:
            conn.execute(text("""
                INSERT INTO mercuriale_prices (region, departement, arrondissement, prix_m2_fcfa)
                VALUES (:region, :dept, :arr, :prix)
            """), {
                "region": r.get("region", ""),
                "dept": r.get("departement", ""),
                "arr": r.get("arrondissement", ""),
                "prix": r.get("prix_m2_fcfa", 0),
            })
        conn.commit()
    print(f"  [OK] Inserted {len(rows)} mercuriale prices")


# ===== STEP 2: Admin boundaries (cmr_admin3) ================================

def seed_admin_boundaries():
    """Restore cmr_admin3 from pg_dump binary into a staging table,
    then copy rows into admin_boundaries."""
    import subprocess

    print("\n=== STEP 2: Administrative boundaries ===")

    db_url = "postgresql://postgres:mkounga10@localhost:5432/house_tracking"

    with engine.connect() as conn:
        # Create staging table for pg_restore
        conn.execute(text("DROP TABLE IF EXISTS cmr_admin3 CASCADE"))
        conn.commit()

    # pg_restore the binary dump into house_tracking
    pg_restore = r"C:\Program Files\PostgreSQL\17\bin\pg_restore.exe"
    result = subprocess.run(
        [pg_restore, "--no-owner", "--no-privileges", "-d", db_url, ADMIN3_DUMP],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        # pg_restore often returns 1 for warnings; check if table exists
        print(f"  pg_restore stderr (may be warnings): {result.stderr[:300]}")

    with engine.connect() as conn:
        # Check if the staging table was created
        check = conn.execute(text(
            "SELECT count(*) FROM information_schema.tables WHERE table_name='cmr_admin3'"
        )).scalar()
        if not check:
            print("  [ERROR] cmr_admin3 table not found after pg_restore")
            return

        count = conn.execute(text("SELECT count(*) FROM cmr_admin3")).scalar()
        print(f"  Restored {count} communes from cmr_admin3")

        # Truncate target
        conn.execute(text("TRUNCATE admin_boundaries RESTART IDENTITY CASCADE"))

        # Insert REGIONS (distinct adm1)
        conn.execute(text("""
            INSERT INTO admin_boundaries (boundary_type, name, code, parent_code, center_lat, center_lon, geometry)
            SELECT DISTINCT ON (adm1_pcode)
                'REGION', adm1_name, adm1_pcode, NULL,
                NULL, NULL, NULL
            FROM cmr_admin3
            WHERE adm1_pcode IS NOT NULL
            ORDER BY adm1_pcode, gid
        """))

        # Insert DEPARTMENTS (distinct adm2)
        conn.execute(text("""
            INSERT INTO admin_boundaries (boundary_type, name, code, parent_code, center_lat, center_lon, geometry)
            SELECT DISTINCT ON (adm2_pcode)
                'DEPARTMENT', COALESCE(adm2_name1, adm2_name), adm2_pcode, adm1_pcode,
                NULL, NULL, NULL
            FROM cmr_admin3
            WHERE adm2_pcode IS NOT NULL
            ORDER BY adm2_pcode, gid
        """))

        # Insert COMMUNES with geometry
        conn.execute(text("""
            INSERT INTO admin_boundaries (boundary_type, name, code, parent_code,
                                          center_lat, center_lon, area_sqkm, geometry)
            SELECT
                'COMMUNE', COALESCE(adm3_name1, adm3_name), adm3_pcode, adm2_pcode,
                center_lat, center_lon, area_sqkm,
                geom
            FROM cmr_admin3
            WHERE adm3_pcode IS NOT NULL
        """))

        total = conn.execute(text("SELECT count(*) FROM admin_boundaries")).scalar()
        conn.commit()
        print(f"  [OK] Inserted {total} admin boundaries (regions + departments + communes)")


# ===== STEP 3: OSM house polygons (bck_houses_immat) =========================

def seed_houses():
    """Stream the 2.4 GB houses file and batch-insert into polygons table.
    Geometry is converted from SRID 3857 -> 4326 on the fly via PostGIS."""
    import os
    print("\n=== STEP 3: OSM house polygons ===")

    file_size = os.path.getsize(HOUSES_FILE)
    print(f"  File size: {file_size / (1024**2):.0f} MB")

    with engine.connect() as conn:
        conn.execute(text("TRUNCATE polygons RESTART IDENTITY CASCADE"))
        conn.commit()

    # We'll use a staging approach: COPY into a staging table, then INSERT
    # into polygons with ST_Transform. This is much faster than row-by-row.
    print("  Creating staging table...")
    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS houses_staging CASCADE"))
        # Create 70 text columns matching the tab-separated backup format
        cols = ", ".join([f"col{i} TEXT" for i in range(70)])
        conn.execute(text(f"CREATE UNLOGGED TABLE houses_staging ({cols})"))
        conn.commit()

    print("  Streaming import via COPY (this will take a few minutes)...")
    # Use psycopg2 copy_expert for fast streaming with raw connection
    raw_conn = engine.raw_connection()
    try:
        cur = raw_conn.cursor()
        with open(HOUSES_FILE, "r", encoding="utf-8", errors="replace") as f:
            cur.copy_expert(
                "COPY houses_staging FROM STDIN WITH (FORMAT text, DELIMITER E'\\t', NULL '\\N')",
                f
            )
        raw_conn.commit()
        count = cur.execute("SELECT count(*) FROM houses_staging")
        count = cur.fetchone()[0]
        print(f"  Imported {count:,} rows into staging table")
    except Exception as e:
        raw_conn.rollback()
        print(f"  [ERROR] COPY failed: {e}")
        return
    finally:
        cur.close()
        raw_conn.close()

    # Insert into polygons from staging with ST_Transform(3857 -> 4326)
    print("  Transforming and inserting into polygons (SRID 3857 -> 4326)...")
    with engine.connect() as conn:
        # Only insert rows that have an immatriculation number (col69) and geometry (col68)
        # Use DISTINCT ON to handle duplicate immatriculation numbers (keep first occurrence)
        conn.execute(text("""
            INSERT INTO polygons (id, osm_id, immatriculation_number, geometry,
                                  area_sqm, building_tag, landuse, name, wall_material, source)
            SELECT
                gen_random_uuid(),
                NULLIF(col0, '')::bigint,
                col69,
                ST_Transform(ST_GeomFromEWKB(decode(col68, 'hex')), 4326),
                NULLIF(col67, '')::float,
                NULLIF(col15, ''),
                NULLIF(col31, ''),
                NULLIF(col38, ''),
                NULLIF(col39, ''),
                'osm'
            FROM (
                SELECT DISTINCT ON (col69) *
                FROM houses_staging
                WHERE col69 IS NOT NULL AND col69 != '' AND col69 != '\\N'
                  AND col68 IS NOT NULL AND col68 != '' AND col68 != '\\N'
                ORDER BY col69, col0
            ) deduped
        """))

        inserted = conn.execute(text("SELECT count(*) FROM polygons")).scalar()
        conn.commit()
        print(f"  [OK] Inserted {inserted:,} polygons into polygons table")

    # Clean up staging
    print("  Dropping staging table...")
    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS houses_staging"))
        conn.commit()

    # Spatial join: assign commune/department/region to polygons from admin_boundaries
    print("  Assigning admin locations via spatial join (commune/dept/region)...")
    with engine.connect() as conn:
        conn.execute(text("""
            UPDATE polygons p
            SET commune = ab.name,
                department = dept.name,
                region = reg.name
            FROM admin_boundaries ab
            LEFT JOIN admin_boundaries dept ON dept.code = ab.parent_code AND dept.boundary_type = 'DEPARTMENT'
            LEFT JOIN admin_boundaries reg  ON reg.code  = dept.parent_code AND reg.boundary_type = 'REGION'
            WHERE ab.boundary_type = 'COMMUNE'
              AND ab.geometry IS NOT NULL
              AND ST_Intersects(ST_Centroid(p.geometry), ab.geometry)
        """))
        updated = conn.execute(text("SELECT count(*) FROM polygons WHERE commune IS NOT NULL")).scalar()
        conn.commit()
        print(f"  [OK] Assigned admin location to {updated:,} polygons")

    # Create spatial index for fast queries
    print("  Creating spatial index on polygons...")
    with engine.connect() as conn:
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_polygons_geom ON polygons USING GIST (geometry)"))
        conn.commit()
    print("  [OK] Spatial index created")


# ===== STEP 4: Airbnb listings ===============================================

def seed_airbnb():
    """Import Airbnb listings and match them to OSM polygons."""
    print("\n=== STEP 4: Airbnb listings ===")

    with engine.connect() as conn:
        conn.execute(text("TRUNCATE airbnb_listings RESTART IDENTITY CASCADE"))
        conn.commit()

    # First, parse the airbnb match CSV to build a lookup: airbnb_id -> (osm_id, immatriculation)
    match_lookup = {}
    with open(AIRBNB_MATCH_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            aid = row.get("id", "").strip().strip('"')
            osm_id = row.get("osm_id", "").strip().strip('"')
            immat = row.get("immatriculation", "").strip().strip('"')
            if aid and osm_id and osm_id.lower() not in ("", "null", "\\n"):
                try:
                    osm_int = int(float(osm_id))
                except (ValueError, TypeError):
                    osm_int = None
                match_lookup[aid] = {
                    "osm_id": osm_int,
                    "immatriculation": immat if immat and immat.lower() not in ("null", "\\n") else None
                }
    print(f"  Loaded {len(match_lookup)} Airbnb->OSM matches")

    # Parse Airbnb listings
    # The file is headerless CSV with WKB point as last column
    listings = []
    with open(AIRBNB_FILE, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()

    # Each listing ends with a WKB hex string. Split on newlines and parse each.
    for line_num, line in enumerate(raw.strip().split("\n"), 1):
        line = line.strip()
        if not line:
            continue

        # The WKB point is the last field -- it's a hex string starting with "01010000"
        # Find it by looking for the last comma-separated hex pattern
        parts = line.rsplit(",", 1)
        if len(parts) < 2:
            continue

        wkb_hex = parts[1].strip()
        rest = parts[0]

        # Parse coordinates from WKB
        try:
            lon, lat = parse_wkb_point(wkb_hex)
        except Exception:
            continue

        # First field is airbnb_id, second is title
        # The file has commas inside descriptions, so we parse carefully
        first_comma = rest.find(",")
        if first_comma == -1:
            continue
        airbnb_id = rest[:first_comma].strip()
        remainder = rest[first_comma+1:]

        # Title is next field
        second_comma = remainder.find(",")
        title = remainder[:second_comma].strip() if second_comma > 0 else remainder.strip()

        # Try to find URL (starts with https://www.airbnb)
        url = None
        url_start = remainder.find("https://www.airbnb")
        if url_start >= 0:
            url_end = remainder.find(",", url_start)
            url = remainder[url_start:url_end] if url_end > url_start else remainder[url_start:]

        # Try to extract JSON blob containing price/rating
        json_data = None
        price = None
        rating = None
        thumbnail = None
        json_start = remainder.find('{"')
        if json_start >= 0:
            # Try to extract the JSON portion
            json_str = remainder[json_start:]
            # Balance braces
            depth = 0
            end_idx = 0
            for i, ch in enumerate(json_str):
                if ch == '{': depth += 1
                elif ch == '}': depth -= 1
                if depth == 0:
                    end_idx = i + 1
                    break
            if end_idx > 0:
                try:
                    json_data = json.loads(json_str[:end_idx])
                    price = json_data.get("price", {}).get("total", {}).get("amountFormatted") if isinstance(json_data.get("price"), dict) else None
                    rating = str(json_data.get("avgRatingA11yLabel", "")) if json_data.get("avgRatingA11yLabel") else None
                    pics = json_data.get("contextualPictures", [])
                    if pics and isinstance(pics, list) and len(pics) > 0:
                        thumbnail = pics[0].get("picture") if isinstance(pics[0], dict) else None
                except (json.JSONDecodeError, TypeError):
                    pass

        # Build match info
        match = match_lookup.get(airbnb_id, {})

        listings.append({
            "airbnb_id": airbnb_id,
            "title": title[:500] if title else None,
            "url": url,
            "price": price,
            "rating": rating,
            "latitude": lat,
            "longitude": lon,
            "thumbnail_url": thumbnail,
            "raw_json": json.dumps(json_data) if json_data else None,
            "wkb_hex": wkb_hex,
            "matched_osm_id": match.get("osm_id"),
            "matched_immatriculation": match.get("immatriculation"),
        })

    print(f"  Parsed {len(listings)} Airbnb listings")

    # Insert into database
    with engine.connect() as conn:
        for listing in listings:
            conn.execute(text("""
                INSERT INTO airbnb_listings
                    (airbnb_id, title, url, price, rating, latitude, longitude,
                     thumbnail_url, raw_json, geometry, matched_osm_id, matched_immatriculation)
                VALUES
                    (:airbnb_id, :title, :url, :price, :rating, :latitude, :longitude,
                     :thumbnail_url, CAST(:raw_json AS jsonb),
                     ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326),
                     :matched_osm_id, :matched_immatriculation)
            """), {
                "airbnb_id": listing["airbnb_id"],
                "title": listing["title"],
                "url": listing["url"],
                "price": listing["price"],
                "rating": listing["rating"],
                "latitude": listing["latitude"],
                "longitude": listing["longitude"],
                "thumbnail_url": listing["thumbnail_url"],
                "raw_json": listing["raw_json"],
                "matched_osm_id": listing["matched_osm_id"],
                "matched_immatriculation": listing["matched_immatriculation"],
            })
        conn.commit()

    # Link airbnb listings to polygon UUIDs via matched_osm_id (osm_id match)
    with engine.connect() as conn:
        conn.execute(text("""
            UPDATE airbnb_listings al
            SET matched_polygon_id = p.id,
                matched_immatriculation = p.immatriculation_number
            FROM polygons p
            WHERE al.matched_osm_id IS NOT NULL
              AND al.matched_osm_id = p.osm_id
        """))

        # Assign admin location via spatial join
        conn.execute(text("""
            UPDATE airbnb_listings al
            SET commune = ab.name,
                department = dept.name,
                region = reg.name
            FROM admin_boundaries ab
            LEFT JOIN admin_boundaries dept ON dept.code = ab.parent_code AND dept.boundary_type = 'DEPARTMENT'
            LEFT JOIN admin_boundaries reg  ON reg.code  = dept.parent_code AND reg.boundary_type = 'REGION'
            WHERE ab.boundary_type = 'COMMUNE'
              AND ab.geometry IS NOT NULL
              AND ST_Contains(ab.geometry, al.geometry)
        """))

        matched = conn.execute(text("SELECT count(*) FROM airbnb_listings WHERE matched_polygon_id IS NOT NULL")).scalar()
        located = conn.execute(text("SELECT count(*) FROM airbnb_listings WHERE commune IS NOT NULL")).scalar()
        conn.commit()
        print(f"  [OK] Inserted {len(listings)} Airbnb listings")
        print(f"       {matched} matched to OSM polygons")
        print(f"       {located} assigned to admin boundaries")


# ===== STEP 5: Create spatial indexes & compute perimeters ===================

def post_process():
    print("\n=== STEP 5: Post-processing ===")
    with engine.connect() as conn:
        # Compute perimeter for polygons
        print("  Computing polygon perimeters...")
        conn.execute(text("""
            UPDATE polygons
            SET perimeter = ST_Perimeter(ST_Transform(geometry, 3857))
            WHERE perimeter IS NULL AND geometry IS NOT NULL
        """))

        # Additional indexes
        print("  Creating additional indexes...")
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_polygons_immat ON polygons (immatriculation_number)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_polygons_commune ON polygons (commune)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_polygons_region ON polygons (region)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_admin_geom ON admin_boundaries USING GIST (geometry)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_airbnb_geom ON airbnb_listings USING GIST (geometry)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_airbnb_matched ON airbnb_listings (matched_immatriculation)"))

        conn.commit()
    print("  [OK] Post-processing complete")


# ===== STEP 6: Summary ======================================================

def print_summary():
    print("\n=== Database Summary ===")
    with engine.connect() as conn:
        for table in ["users", "admin_boundaries", "mercuriale_prices", "polygons", "airbnb_listings", "properties"]:
            count = conn.execute(text(f"SELECT count(*) FROM {table}")).scalar()
            print(f"  {table:25s} {count:>12,} rows")

        # Polygon stats
        with_commune = conn.execute(text("SELECT count(*) FROM polygons WHERE commune IS NOT NULL")).scalar()
        total_polygons = conn.execute(text("SELECT count(*) FROM polygons")).scalar()
        print(f"\n  Polygons with admin location: {with_commune:,} / {total_polygons:,}")

        # Airbnb stats
        matched = conn.execute(text("SELECT count(*) FROM airbnb_listings WHERE matched_polygon_id IS NOT NULL")).scalar()
        total_airbnb = conn.execute(text("SELECT count(*) FROM airbnb_listings")).scalar()
        print(f"  Airbnb matched to polygons:   {matched:,} / {total_airbnb:,}")

        # Mercuriale coverage
        regions = conn.execute(text("SELECT count(DISTINCT region) FROM mercuriale_prices")).scalar()
        print(f"  Mercuriale regions:           {regions}")


# ===== Main ==================================================================

def main():
    step = sys.argv[1].replace("--step=", "") if len(sys.argv) > 1 and sys.argv[1].startswith("--step") else None
    if len(sys.argv) > 2:
        step = sys.argv[2]

    steps = {
        "mercuriale": seed_mercuriale,
        "admin": seed_admin_boundaries,
        "houses": seed_houses,
        "airbnb": seed_airbnb,
        "postprocess": post_process,
    }

    if step:
        if step in steps:
            steps[step]()
        else:
            print(f"Unknown step: {step}. Available: {', '.join(steps.keys())}")
            sys.exit(1)
    else:
        print("=" * 60)
        print("  House Tracking -- Real Data Seeder")
        print("=" * 60)
        seed_mercuriale()
        seed_admin_boundaries()
        seed_houses()
        seed_airbnb()
        post_process()

    print_summary()
    print("\n[DONE] Seeding complete!")


if __name__ == "__main__":
    main()
