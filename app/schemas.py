"""
Pydantic schemas for request validation and response serialization.

Enforces allowed categories, payment methods, positive monetary amounts,
and clean OpenAPI/Swagger examples.
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator


class ExpenseCategory(str, Enum):
    """Supported student expense categories."""

    FOOD = "Food"
    TRANSPORTATION = "Transportation"
    SCHOOL_SUPPLIES = "School Supplies"
    PRINTING = "Printing"
    INTERNET = "Internet"
    ACCOMMODATION = "Accommodation"
    ENTERTAINMENT = "Entertainment"
    OTHERS = "Others"


class PaymentMethod(str, Enum):
    """Supported payment methods."""

    CASH = "Cash"
    GCASH = "GCash"
    BANK_TRANSFER = "Bank Transfer"
    OTHERS = "Others"


class ExpenseBase(BaseModel):
    """Shared fields and validation rules for expense creation and updates."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=150,
        description="Short name of the expense (e.g., Lunch, Jeepney Fare).",
        examples=["Lunch"],
    )
    description: str | None = Field(
        default=None,
        max_length=500,
        description="Optional notes or details about the expense.",
        examples=["Lunch at school canteen"],
    )
    amount: Decimal = Field(
        ...,
        gt=Decimal("0"),
        max_digits=10,
        decimal_places=2,
        description="Expense amount in PHP (must be greater than 0, up to 2 decimal places).",
        examples=[75.00],
    )
    category: ExpenseCategory = Field(
        ...,
        description="Category of the expense.",
        examples=[ExpenseCategory.FOOD],
    )
    payment_method: PaymentMethod = Field(
        ...,
        description="Payment method used.",
        examples=[PaymentMethod.CASH],
    )
    expense_date: date = Field(
        ...,
        description="Date the expense occurred (YYYY-MM-DD).",
        examples=["2026-12-25"],
    )

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        """Ensure title contains non-whitespace characters."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty or whitespace only.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        """Trim surrounding whitespace on optional description."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None


class ExpenseCreate(ExpenseBase):
    """Schema for creating a new expense (`POST /api/v1/expenses`)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Lunch",
                "description": "Lunch at school canteen",
                "amount": 75.00,
                "category": "Food",
                "payment_method": "Cash",
                "expense_date": "2026-12-25",
            }
        }
    )


class ExpenseUpdate(ExpenseBase):
    """Schema for updating an existing expense (`PUT /api/v1/expenses/{id}`)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Lunch and Bottled Water",
                "description": "Updated lunch total at school canteen",
                "amount": 90.00,
                "category": "Food",
                "payment_method": "GCash",
                "expense_date": "2026-12-25",
            }
        }
    )


class ExpenseResponse(ExpenseBase):
    """Schema returned for a single expense record."""

    id: int = Field(..., description="Unique expense identifier.", examples=[1])
    created_at: datetime = Field(
        ...,
        description="Timestamp when the record was created.",
        examples=["2026-12-25T10:30:00"],
    )
    updated_at: datetime = Field(
        ...,
        description="Timestamp when the record was last updated.",
        examples=["2026-12-25T10:30:00"],
    )

    model_config = ConfigDict(from_attributes=True)

    @field_serializer("amount")
    def serialize_amount(self, value: Decimal) -> float:
        """Serialize Decimal amount as a JSON number rounded to 2 decimal places."""
        return round(float(value), 2)


class DeleteExpenseResponse(BaseModel):
    """Schema returned when an expense is deleted."""

    message: str = Field(..., examples=["Expense deleted successfully"])
    id: int = Field(..., examples=[1])


class ErrorResponse(BaseModel):
    """Standard error payload returned for 400 and 404 responses."""

    detail: str = Field(..., description="Human-readable explanation of the error.", examples=["Expense not found"])


class CategoryBreakdown(BaseModel):
    """Total spending and transaction count for a single category."""

    category: str = Field(..., examples=["Food"])
    total_amount: float = Field(..., examples=[350.00])
    count: int = Field(..., examples=[4])


class ExpenseSummaryResponse(BaseModel):
    """Aggregated spending summary across recorded expenses."""

    total_expenses: float = Field(..., description="Sum of all matching expenses.", examples=[850.00])
    expense_count: int = Field(..., description="Number of matching expense records.", examples=[8])
    by_category: list[CategoryBreakdown] = Field(
        default_factory=list,
        description="Spending breakdown grouped by expense category.",
    )
