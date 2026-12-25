"""
Database configuration and session management for StudentWallet API.

Connects SQLAlchemy to PostgreSQL using the DATABASE_URL environment variable
loaded from the `.env` file.
"""

import os
from collections.abc import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Load environment variables from .env file in the project root
load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/studentwallet_db",
)

# Use SQLite-specific connect_args only if a SQLite URL is configured (e.g., local fallback/testing)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a database session per request
    and guarantees it is closed once the request finishes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
