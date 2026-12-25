"""
Entry point for StudentWallet API.

Initializes the FastAPI application, creates database tables on startup,
and mounts the expense routes.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routes import expenses


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create database tables automatically on application startup."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="StudentWallet API",
    description=(
        "A RESTful API for Student Expense Tracking and Budget Management. "
        "Helps students record, retrieve, filter, update, delete, and summarize "
        "their daily allowance and expenses."
    ),
    version="1.0.0",
    lifespan=lifespan,
    contact={
        "name": "StudentWallet API",
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(expenses.router)


@app.get("/", tags=["Health"], summary="API Welcome & Health Check")
def root() -> dict[str, str]:
    """Return basic API metadata and documentation links."""
    return {
        "message": "Welcome to StudentWallet API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
    }
