"""
Automated unit tests for StudentWallet API using Pytest and FastAPI TestClient.

Uses an isolated test database so running tests never modifies your production
PostgreSQL records. Set `TEST_DATABASE_URL` in your environment to test
against a dedicated PostgreSQL test database; otherwise an isolated in-memory
SQLite database is used automatically.
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure the app never connects to the production database during test import
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from app import main as app_main  # noqa: E402
from app.database import Base, get_db  # noqa: E402

if TEST_DATABASE_URL.startswith("sqlite"):
    test_engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    test_engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

# Redirect application startup engine to the isolated test engine
app_main.engine = test_engine


def override_get_db():
    """Yield an isolated database session for each test request."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app_main.app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_database():
    """Recreate all tables before each test to ensure complete test isolation."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client():
    """Provide a FastAPI TestClient instance."""
    with TestClient(app_main.app) as test_client:
        yield test_client


SAMPLE_EXPENSE = {
    "title": "Lunch",
    "description": "Lunch at school canteen",
    "amount": 75.00,
    "category": "Food",
    "payment_method": "Cash",
    "expense_date": "2026-12-25",
}


# ---------------------------------------------------------------------------
# Core Rubric Tests (5 Required Tests)
# ---------------------------------------------------------------------------


def test_create_expense(client: TestClient):
    """Test 1: Creating a valid expense returns HTTP 201 and the saved record."""
    response = client.post("/api/v1/expenses", json=SAMPLE_EXPENSE)

    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["title"] == "Lunch"
    assert data["description"] == "Lunch at school canteen"
    assert data["amount"] == 75.0
    assert data["category"] == "Food"
    assert data["payment_method"] == "Cash"
    assert data["expense_date"] == "2026-12-25"
    assert "created_at" in data
    assert "updated_at" in data


def test_retrieve_expenses(client: TestClient):
    """Test 2: Retrieving all expenses returns HTTP 200 and a list of records."""
    client.post("/api/v1/expenses", json=SAMPLE_EXPENSE)
    client.post(
        "/api/v1/expenses",
        json={
            "title": "Jeepney Fare",
            "description": "Commute to university",
            "amount": 26.00,
            "category": "Transportation",
            "payment_method": "Cash",
            "expense_date": "2026-12-25",
        },
    )

    response = client.get("/api/v1/expenses")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    titles = {item["title"] for item in data}
    assert titles == {"Lunch", "Jeepney Fare"}


def test_update_expense(client: TestClient):
    """Test 3: Updating an existing expense returns HTTP 200 with updated fields."""
    created = client.post("/api/v1/expenses", json=SAMPLE_EXPENSE).json()
    expense_id = created["id"]

    updated_payload = {
        "title": "Lunch and Bottled Water",
        "description": "Updated lunch total at school canteen",
        "amount": 95.50,
        "category": "Food",
        "payment_method": "GCash",
        "expense_date": "2026-12-25",
    }

    response = client.put(f"/api/v1/expenses/{expense_id}", json=updated_payload)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == expense_id
    assert data["title"] == "Lunch and Bottled Water"
    assert data["amount"] == 95.5
    assert data["payment_method"] == "GCash"


def test_delete_expense(client: TestClient):
    """Test 4: Deleting an existing expense returns HTTP 200 and removes the record."""
    created = client.post("/api/v1/expenses", json=SAMPLE_EXPENSE).json()
    expense_id = created["id"]

    delete_response = client.delete(f"/api/v1/expenses/{expense_id}")
    assert delete_response.status_code == 200
    assert delete_response.json() == {
        "message": "Expense deleted successfully",
        "id": expense_id,
    }

    # Verify the record no longer exists
    follow_up = client.get(f"/api/v1/expenses/{expense_id}")
    assert follow_up.status_code == 404


def test_retrieve_nonexistent_expense(client: TestClient):
    """Test 5: Retrieving a nonexistent expense returns HTTP 404 with error detail."""
    response = client.get("/api/v1/expenses/9999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Expense not found"}


# ---------------------------------------------------------------------------
# Additional Feature & Validation Tests
# ---------------------------------------------------------------------------


def test_retrieve_single_expense(client: TestClient):
    """Retrieving a single existing expense by ID returns HTTP 200."""
    created = client.post("/api/v1/expenses", json=SAMPLE_EXPENSE).json()
    response = client.get(f"/api/v1/expenses/{created['id']}")

    assert response.status_code == 200
    assert response.json()["title"] == "Lunch"


def test_filter_expenses(client: TestClient):
    """Filtering by category, date, and payment method narrows results accurately."""
    client.post("/api/v1/expenses", json=SAMPLE_EXPENSE)
    client.post(
        "/api/v1/expenses",
        json={
            "title": "Notebook",
            "description": "Math notebook",
            "amount": 50.00,
            "category": "School Supplies",
            "payment_method": "GCash",
            "expense_date": "2026-12-24",
        },
    )

    by_category = client.get("/api/v1/expenses", params={"category": "Food"})
    assert by_category.status_code == 200
    assert len(by_category.json()) == 1
    assert by_category.json()[0]["title"] == "Lunch"

    by_date = client.get("/api/v1/expenses", params={"expense_date": "2026-12-24"})
    assert by_date.status_code == 200
    assert len(by_date.json()) == 1
    assert by_date.json()[0]["title"] == "Notebook"

    by_payment = client.get("/api/v1/expenses", params={"payment_method": "GCash"})
    assert by_payment.status_code == 200
    assert len(by_payment.json()) == 1
    assert by_payment.json()[0]["payment_method"] == "GCash"


def test_expense_summary(client: TestClient):
    """Summary endpoint returns accurate total spending and category breakdown."""
    client.post("/api/v1/expenses", json=SAMPLE_EXPENSE)  # 75.00 Food
    client.post(
        "/api/v1/expenses",
        json={
            "title": "Snacks",
            "description": "Afternoon merienda",
            "amount": 45.00,
            "category": "Food",
            "payment_method": "Cash",
            "expense_date": "2026-12-25",
        },
    )
    client.post(
        "/api/v1/expenses",
        json={
            "title": "Printing",
            "description": "Lab report printouts",
            "amount": 30.00,
            "category": "Printing",
            "payment_method": "GCash",
            "expense_date": "2026-12-25",
        },
    )

    response = client.get("/api/v1/expenses/summary")

    assert response.status_code == 200
    data = response.json()
    assert data["total_expenses"] == 150.0
    assert data["expense_count"] == 3
    assert data["by_category"][0] == {
        "category": "Food",
        "total_amount": 120.0,
        "count": 2,
    }
    assert data["by_category"][1] == {
        "category": "Printing",
        "total_amount": 30.0,
        "count": 1,
    }


def test_create_expense_validation_error(client: TestClient):
    """Invalid amount or category returns HTTP 422 Validation Error."""
    invalid_payload = {
        **SAMPLE_EXPENSE,
        "amount": -25.00,
        "category": "InvalidCategory",
    }

    response = client.post("/api/v1/expenses", json=invalid_payload)
    assert response.status_code == 422


def test_invalid_expense_id_returns_bad_request(client: TestClient):
    """Requesting a zero or negative expense ID returns HTTP 400 Bad Request."""
    response = client.get("/api/v1/expenses/0")

    assert response.status_code == 400
    assert response.json() == {"detail": "Expense ID must be a positive integer"}


def test_openapi_schema_documents_endpoints_and_errors(client: TestClient):
    """OpenAPI/Swagger specification exposes all CRUD routes and error responses."""
    response = client.get("/openapi.json")

    assert response.status_code == 200
    spec = response.json()
    assert "/api/v1/expenses" in spec["paths"]
    assert "/api/v1/expenses/{expense_id}" in spec["paths"]
    assert "/api/v1/expenses/summary" in spec["paths"]
    get_single_responses = spec["paths"]["/api/v1/expenses/{expense_id}"]["get"]["responses"]
    assert "200" in get_single_responses
    assert "400" in get_single_responses
    assert "404" in get_single_responses
