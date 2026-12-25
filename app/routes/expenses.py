"""
Expense CRUD, filtering, and summary endpoints for StudentWallet API.

All routes are mounted under `/api/v1/expenses`.
Note: Static paths such as `/summary` are registered before `/{expense_id}`
to prevent FastAPI path-parameter conflicts (HTTP 422).
"""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Expense
from app.schemas import (
    CategoryBreakdown,
    DeleteExpenseResponse,
    ErrorResponse,
    ExpenseCategory,
    ExpenseCreate,
    ExpenseResponse,
    ExpenseSummaryResponse,
    ExpenseUpdate,
    PaymentMethod,
)

router = APIRouter(
    prefix="/api/v1/expenses",
    tags=["Expenses"],
)

# Reusable OpenAPI error response definitions so Swagger UI shows exact error JSON shapes
BAD_REQUEST_RESPONSE = {
    "model": ErrorResponse,
    "description": "Bad request (e.g., invalid expense ID or invalid filter range).",
    "content": {
        "application/json": {
            "example": {"detail": "Expense ID must be a positive integer"}
        }
    },
}

NOT_FOUND_RESPONSE = {
    "model": ErrorResponse,
    "description": "Expense not found.",
    "content": {
        "application/json": {
            "example": {"detail": "Expense not found"}
        }
    },
}

VALIDATION_ERROR_RESPONSE = {
    "description": "Validation error in request body or query parameters.",
    "content": {
        "application/json": {
            "example": {
                "detail": [
                    {
                        "type": "greater_than",
                        "loc": ["body", "amount"],
                        "msg": "Input should be greater than 0",
                        "input": -50,
                    }
                ]
            }
        }
    },
}


def _validate_positive_id(expense_id: int) -> None:
    """Raise HTTP 400 if the supplied expense ID is zero or negative."""
    if expense_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Expense ID must be a positive integer",
        )


@router.post(
    "",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new expense",
    responses={
        201: {"description": "Expense created successfully."},
        400: BAD_REQUEST_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def create_expense(expense: ExpenseCreate, db: Session = Depends(get_db)) -> Expense:
    """Create and persist a new student expense record."""
    db_expense = Expense(
        title=expense.title,
        description=expense.description,
        amount=expense.amount,
        category=expense.category.value,
        payment_method=expense.payment_method.value,
        expense_date=expense.expense_date,
    )
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    return db_expense


@router.get(
    "",
    response_model=list[ExpenseResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve all expenses (with optional filters)",
    responses={
        200: {"description": "List of matching expenses returned."},
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def get_expenses(
    category: ExpenseCategory | None = Query(
        default=None,
        description="Filter expenses by category (e.g., Food, Transportation).",
    ),
    expense_date: date | None = Query(
        default=None,
        description="Filter expenses by exact date (YYYY-MM-DD).",
    ),
    payment_method: PaymentMethod | None = Query(
        default=None,
        description="Filter expenses by payment method (e.g., Cash, GCash).",
    ),
    db: Session = Depends(get_db),
) -> list[Expense]:
    """Retrieve all recorded expenses, optionally filtered by category, date, or payment method."""
    query = db.query(Expense)

    if category is not None:
        query = query.filter(Expense.category == category.value)
    if expense_date is not None:
        query = query.filter(Expense.expense_date == expense_date)
    if payment_method is not None:
        query = query.filter(Expense.payment_method == payment_method.value)

    return query.order_by(Expense.expense_date.desc(), Expense.id.desc()).all()


@router.get(
    "/summary",
    response_model=ExpenseSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get total spending summary",
    responses={
        200: {"description": "Aggregated spending totals returned."},
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def get_expense_summary(
    expense_date: date | None = Query(
        default=None,
        description="Optional date filter (YYYY-MM-DD) for daily spending summary.",
    ),
    payment_method: PaymentMethod | None = Query(
        default=None,
        description="Optional payment method filter.",
    ),
    db: Session = Depends(get_db),
) -> ExpenseSummaryResponse:
    """Calculate total spending and category breakdown across recorded expenses."""
    query = db.query(
        Expense.category,
        func.coalesce(func.sum(Expense.amount), 0).label("total_amount"),
        func.count(Expense.id).label("count"),
    )

    if expense_date is not None:
        query = query.filter(Expense.expense_date == expense_date)
    if payment_method is not None:
        query = query.filter(Expense.payment_method == payment_method.value)

    rows = (
        query.group_by(Expense.category)
        .order_by(func.sum(Expense.amount).desc())
        .all()
    )

    by_category = [
        CategoryBreakdown(
            category=row.category,
            total_amount=round(float(row.total_amount), 2),
            count=row.count,
        )
        for row in rows
    ]
    total_expenses = round(sum(item.total_amount for item in by_category), 2)
    expense_count = sum(item.count for item in by_category)

    return ExpenseSummaryResponse(
        total_expenses=total_expenses,
        expense_count=expense_count,
        by_category=by_category,
    )


@router.get(
    "/{expense_id}",
    response_model=ExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve a single expense by ID",
    responses={
        200: {"description": "Expense record found."},
        400: BAD_REQUEST_RESPONSE,
        404: NOT_FOUND_RESPONSE,
    },
)
def get_expense(expense_id: int, db: Session = Depends(get_db)) -> Expense:
    """Retrieve one expense record by its unique ID."""
    _validate_positive_id(expense_id)

    expense = db.query(Expense).filter(Expense.id == expense_id).first()
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )
    return expense


@router.put(
    "/{expense_id}",
    response_model=ExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Update an existing expense",
    responses={
        200: {"description": "Expense updated successfully."},
        400: BAD_REQUEST_RESPONSE,
        404: NOT_FOUND_RESPONSE,
        422: VALIDATION_ERROR_RESPONSE,
    },
)
def update_expense(
    expense_id: int,
    expense_update: ExpenseUpdate,
    db: Session = Depends(get_db),
) -> Expense:
    """Replace the fields of an existing expense record."""
    _validate_positive_id(expense_id)

    db_expense = db.query(Expense).filter(Expense.id == expense_id).first()
    if db_expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )

    db_expense.title = expense_update.title
    db_expense.description = expense_update.description
    db_expense.amount = expense_update.amount
    db_expense.category = expense_update.category.value
    db_expense.payment_method = expense_update.payment_method.value
    db_expense.expense_date = expense_update.expense_date

    db.commit()
    db.refresh(db_expense)
    return db_expense


@router.delete(
    "/{expense_id}",
    response_model=DeleteExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete an expense",
    responses={
        200: {"description": "Expense deleted successfully."},
        400: BAD_REQUEST_RESPONSE,
        404: NOT_FOUND_RESPONSE,
    },
)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
) -> DeleteExpenseResponse:
    """Permanently delete an expense record by its ID."""
    _validate_positive_id(expense_id)

    db_expense = db.query(Expense).filter(Expense.id == expense_id).first()
    if db_expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )

    db.delete(db_expense)
    db.commit()
    return DeleteExpenseResponse(
        message="Expense deleted successfully",
        id=expense_id,
    )
