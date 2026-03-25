"""
Database initialization script for House Tracking system.
Creates PostGIS extension, tables, and a default admin user.

Usage:
    python init_db.py          - Create tables + admin user only
    python seed_data.py        - Full seed with test polygons, properties & GPS logs
"""

from sqlalchemy import text
from app.database import engine, SessionLocal, Base
from app.models import User, Polygon, Property, PropertyPhoto, GPSLog
from app.utils.security import get_password_hash
from datetime import datetime


def init_db():
    """Initialize database with PostGIS extension and default admin."""

    # Create PostGIS extension
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        conn.commit()
    print("[OK] PostGIS extension enabled.")

    # Create all tables
    Base.metadata.create_all(bind=engine)
    print("[OK] Database tables created.")

    # Create default admin user via ORM session
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.username == "admin").first()
        if not existing:
            admin_user = User(
                username="admin",
                email="admin@irscameroon.gov.cm",
                hashed_password=get_password_hash("admin123"),
                full_name="Administrator",
                phone=None,
                is_active=True,
                is_superuser=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            db.add(admin_user)
            db.commit()
            print("[OK] Admin user created (username: admin, password: admin123)")
        else:
            print("[OK] Admin user already exists.")
    except Exception as e:
        db.rollback()
        print(f"[ERROR] {e}")
        raise
    finally:
        db.close()

    print("\nDatabase initialized successfully.")
    print("Run 'python seed_data.py' to populate with test data.")


if __name__ == "__main__":
    init_db()
