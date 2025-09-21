"""
Database configuration and session management.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from app.utils.config import get_settings
from app.telemetry.logging import get_logger

logger = get_logger(__name__)

# SQLAlchemy base class
Base = declarative_base()

# Global engine and session maker
engine = None
SessionLocal = None


def init_db() -> None:
    """Initialize database connection."""
    global engine, SessionLocal
    
    settings = get_settings()
    logger.info("Initializing database connection", database_url=settings.database_url.split('@')[0] + '@***')
    
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_recycle=300,
        echo=settings.app_env == "dev"
    )
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    logger.info("Database connection initialized")


def get_db() -> Generator[Session, None, None]:
    """Dependency to get database session."""
    if SessionLocal is None:
        init_db()
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables() -> None:
    """Create all database tables."""
    if engine is None:
        init_db()
    
    logger.info("Creating database tables")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")