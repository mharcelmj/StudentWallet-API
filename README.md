# StudentWallet API

**StudentWallet API: A RESTful API for Student Expense Tracking and Budget Management**

- **Live Deployed API:** https://studentwallet-api.onrender.com
- **Live Swagger UI (Interactive Docs):** https://studentwallet-api.onrender.com/docs
- **Live ReDoc:** https://studentwallet-api.onrender.com/redoc
- **GitHub Repository:** https://github.com/mharcelmj/StudentWallet-API

> *Note: Hosted on Render's free tier backed by Supabase PostgreSQL — if the service has been idle, the first request may take ~30–50 seconds to wake up.*

## 1. Project Overview & Problem Statement

Many students struggle to manage their daily allowance because they do not consistently track their expenses across food, transportation, school supplies, printing, and other daily costs. Manual expense recording can lead to inaccurate records, overspending, and difficulty monitoring remaining budgets.

**StudentWallet API** solves this problem by providing a centralized, validated, RESTful backend service that lets students record, retrieve, filter, update, delete, and summarize their expenses with accurate decimal accounting in PostgreSQL.

## 2. Project Scoping & Data Model

- **Primary Resource:** `Expense` (`/api/v1/expenses`)
- **Supported Operations:** Full CRUD (`POST`, `GET`, `PUT`, `DELETE`) plus query filtering and spending summaries.

### Expense Resource Fields

| Field | Data Type | Required | Description / Constraints |
| :--- | :--- | :--- | :--- |
| `id` | Integer | Automatic | Unique primary key, auto-incremented |
| `title` | String (max 150) | Yes | Short non-blank expense name (e.g., `Lunch`) |
| `description` | String (max 500) | No | Optional notes about the expense |
| `amount` | Decimal `NUMERIC(10, 2)` | Yes | Must be `> 0`, up to 2 decimal places |
| `category` | String (Enum) | Yes | `Food`, `Transportation`, `School Supplies`, `Printing`, `Internet`, `Accommodation`, `Entertainment`, `Others` |
| `payment_method` | String (Enum) | Yes | `Cash`, `GCash`, `Bank Transfer`, `Others` |
| `expense_date` | Date (`YYYY-MM-DD`) | Yes | Date the expense occurred |
| `created_at` | Timestamp | Automatic | Record creation timestamp |
| `updated_at` | Timestamp | Automatic | Record last-updated timestamp |

## 3. Technology Stack

| Role | Technology |
| :--- | :--- |
| Programming Language | Python 3.10+ |
| Backend Framework | FastAPI |
| Database | PostgreSQL (with SQLAlchemy 2.0 ORM; also compatible with SQLite for quick local runs) |
| Validation | Pydantic v2 |
| Public/Technical API Contract | OpenAPI 3.1 / Swagger UI (`/docs`, `/openapi.json`, and exported `docs/openapi.json`) |
| Manual API Testing | Postman (`postman/StudentWallet_Collection.json`) |
| Automated Unit Testing | Pytest + FastAPI `TestClient` |

## 4. System Architecture

```text
+-------------------------------+
| Client (Postman / Swagger UI) |
+---------------+---------------+
                |  HTTP Request (JSON)
                v
+---------------+---------------+
|        FastAPI Server         |
|  - Pydantic Input Validation  |
|  - RESTful CRUD & Summary     |
+---------------+---------------+
                |  SQLAlchemy ORM Queries
                v
+---------------+---------------+
|      PostgreSQL Database      |
|       (expenses table)        |
+-------------------------------+
```

```mermaid
flowchart LR
    Client["Client / Postman / Swagger UI"] -->|"HTTP Request / JSON"| FastAPI["FastAPI Server<br/>(Validation & CRUD Routes)"]
    FastAPI -->|"ORM Queries"| SQLAlchemy["SQLAlchemy"]
    SQLAlchemy -->|"SQL / NUMERIC Storage"| Postgres[("PostgreSQL Database<br/>(expenses table)")]
    Postgres --> SQLAlchemy
    SQLAlchemy --> FastAPI
    FastAPI -->|"JSON Response + Status Code"| Client
```

## 5. Project Folder Structure

```text
StudentWallet-API/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point & startup lifecycle
│   ├── database.py          # Database engine, session factory, and get_db dependency
│   ├── models.py            # SQLAlchemy Expense table model
│   ├── schemas.py           # Pydantic request/response & error schemas
│   └── routes/
│       ├── __init__.py
│       └── expenses.py      # CRUD, filtering, and summary endpoints
├── docs/
│   └── openapi.json         # Exported OpenAPI specification (API contract)
├── postman/
│   └── StudentWallet_Collection.json
├── tests/
│   ├── __init__.py
│   └── test_expenses.py     # Automated Pytest unit test suite
├── .env                     # Local database credentials (ignored by Git)
├── .env.example             # Environment variable template
├── .gitignore
├── pytest.ini
├── requirements.txt
└── README.md
```

## 6. Setup & Installation Instructions

### Prerequisites
- [Python 3.10+](https://www.python.org/downloads/)
- [PostgreSQL 14+](https://www.postgresql.org/download/) (recommended) — or use SQLite for instant file-based setup
- [Postman](https://www.postman.com/downloads/) (optional, for endpoint demonstrations)

### Local Setup Steps

1. **Clone the repository and enter the project directory:**
   ```bash
   git clone https://github.com/mharcelmj/StudentWallet-API.git
   cd StudentWallet-API
   ```

2. **Create and activate a Python virtual environment:**

   **Windows (PowerShell):**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   **macOS / Linux:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure the database:**
   - **Option B (Recommended — PostgreSQL):**
     Create the database in `psql` or **pgAdmin**:
     ```sql
     CREATE DATABASE studentwallet_db;
     ```
     Copy `.env.example` to `.env` and update your credentials:
     ```env
     DATABASE_URL=postgresql+psycopg2://postgres:your_password_here@localhost:5432/studentwallet_db
     ```
   - **Option A (Quick Local Testing — SQLite, zero database install):**
     Set `.env` to:
     ```env
     DATABASE_URL=sqlite:///./studentwallet.db
     ```

   > **Security Note:** Never commit your `.env` file to GitHub. It is already listed in `.gitignore`.

5. **Run the API server locally:**
   ```bash
   uvicorn app.main:app --reload
   ```
   Tables are created automatically on startup. Access the live documentation at:
   - **Swagger UI (Interactive Contract):** `http://127.0.0.1:8000/docs`
   - **ReDoc:** `http://127.0.0.1:8000/redoc`
   - **Raw OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json` (also exported offline in `docs/openapi.json`)

## 7. Public / Technical Reference (API Contract Summary)

### Endpoint Overview

| Method | Endpoint | Description | Success Code |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | API welcome message and documentation links | `200 OK` |
| `POST` | `/api/v1/expenses` | Create a new expense | `201 Created` |
| `GET` | `/api/v1/expenses` | Retrieve all expenses (optional filters: `?category=`, `?expense_date=`, `?payment_method=`) | `200 OK` |
| `GET` | `/api/v1/expenses/summary` | Retrieve total spending and category breakdown | `200 OK` |
| `GET` | `/api/v1/expenses/{id}` | Retrieve a single expense by ID | `200 OK` |
| `PUT` | `/api/v1/expenses/{id}` | Update an existing expense by ID | `200 OK` |
| `DELETE` | `/api/v1/expenses/{id}` | Delete an expense by ID | `200 OK` |

### Request & Response Examples

#### Create Expense — `POST /api/v1/expenses`
Request body:
```json
{
  "title": "Lunch",
  "description": "Lunch at school canteen",
  "amount": 75.00,
  "category": "Food",
  "payment_method": "Cash",
  "expense_date": "2026-12-25"
}
```
Response (`201 Created`):
```json
{
  "id": 1,
  "title": "Lunch",
  "description": "Lunch at school canteen",
  "amount": 75.0,
  "category": "Food",
  "payment_method": "Cash",
  "expense_date": "2026-12-25",
  "created_at": "2026-12-25T10:30:00",
  "updated_at": "2026-12-25T10:30:00"
}
```

#### Update Expense — `PUT /api/v1/expenses/{id}`
Request body:
```json
{
  "title": "Lunch and Bottled Water",
  "description": "Updated lunch total at school canteen",
  "amount": 90.00,
  "category": "Food",
  "payment_method": "GCash",
  "expense_date": "2026-12-25"
}
```
Response (`200 OK`): Returns the updated `ExpenseResponse` JSON object.

#### Delete Expense — `DELETE /api/v1/expenses/{id}`
Response (`200 OK`):
```json
{
  "message": "Expense deleted successfully",
  "id": 1
}
```

#### Expense Summary — `GET /api/v1/expenses/summary`
Response (`200 OK`):
```json
{
  "total_expenses": 150.0,
  "expense_count": 3,
  "by_category": [
    { "category": "Food", "total_amount": 120.0, "count": 2 },
    { "category": "Printing", "total_amount": 30.0, "count": 1 }
  ]
}
```

### Error Handling & Status Codes

| Status Code | Meaning | Example JSON Response |
| :--- | :--- | :--- |
| `400 Bad Request` | Invalid identifier (e.g., `expense_id <= 0`) | `{"detail": "Expense ID must be a positive integer"}` |
| `404 Not Found` | Expense ID does not exist | `{"detail": "Expense not found"}` |
| `422 Unprocessable Entity` | Missing required fields, `amount <= 0`, or invalid category/payment method | `{"detail": [{"type": "greater_than", "loc": ["body", "amount"], "msg": "Input should be greater than 0", "input": -50}]}` |
| `500 Internal Server Error` | Unexpected server/database error | `{"detail": "Internal Server Error"}` |

## 8. Testing Instructions

### Automated Unit Tests (Pytest)

Run the automated test suite from the project root:

```bash
pytest -v
```

Tests run against an isolated in-memory database by default so your production PostgreSQL records are never modified. The suite verifies:
- Creating an expense (`201 Created`)
- Retrieving all expenses and a single expense (`200 OK`)
- Filtering expenses by category, date, and payment method (`200 OK`)
- Calculating the spending summary (`200 OK`)
- Updating an expense (`200 OK`)
- Deleting an expense and confirming removal (`200 OK` -> `404 Not Found`)
- Error handling for invalid IDs (`400 Bad Request`), missing records (`404 Not Found`), and invalid payloads (`422 Unprocessable Entity`)
- OpenAPI specification completeness (`/openapi.json`)

To run tests against a dedicated PostgreSQL test database instead:
```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg2://postgres:your_password@localhost:5432/studentwallet_test_db"
pytest -v
```

### Postman Demonstration

1. Start the server with `uvicorn app.main:app --reload`.
2. Import `postman/StudentWallet_Collection.json` into Postman.
3. Run the requests in order (`1. Create Expense` saves the returned ID into `{{expense_id}}` automatically for subsequent requests).

## 9. API Design Choices

- **URL Versioning (`/api/v1/expenses`)**: Including `/v1` in the URL allows breaking changes to be introduced in `/v2` later without disrupting existing clients.
- **Plural Noun Resource Paths & Standard HTTP Verbs**: Operations rely on HTTP methods (`POST`, `GET`, `PUT`, `DELETE`) on `/api/v1/expenses` rather than embedding action verbs like `/deleteExpense` in URLs.
- **Meaningful HTTP Status Codes**: Returns `201` on resource creation, `200` on successful reads/updates/deletes, `400` for invalid IDs, `404` when a resource does not exist, and `422` for schema validation failures.
- **Route Registration Order (`/summary` before `/{expense_id}`)**: Static routes are declared before dynamic integer path parameters so `/api/v1/expenses/summary` never collides with `/{expense_id}`.
- **Exact Monetary Storage (`NUMERIC(10, 2)`)**: Avoids floating-point rounding errors common with binary `FLOAT` types when summing currency values.
- **Strict Enums & Auto-Generated OpenAPI Contract**: Enum validation guarantees clean category/payment data while automatically documenting valid options and error shapes in Swagger UI (`/docs`) and `docs/openapi.json`.
