from datetime import date, time
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Transaction(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    transaction_date: date
    transaction_time: time | None = None
    description: str = Field(min_length=1, max_length=1000)
    merchant: str | None = Field(default=None, max_length=200)
    amount: Decimal = Field(gt=Decimal("0"), max_digits=14, decimal_places=2)
    currency: Literal["INR"] = "INR"
    direction: Literal["debit", "credit"]
    classification: Literal["expense", "income", "refund", "transfer", "investment", "unknown"] = "unknown"
    category: str = "Uncategorised"
    source: Literal["Paytm", "PhonePe", "CSV"]
    payment_method: str | None = None
    reference_id: str | None = None
    notes: str | None = None
    account: str | None = None
    source_location: str | None = None

    @field_validator("description")
    @classmethod
    def description_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Description is required")
        return value.strip()

    @field_validator("amount", mode="before")
    @classmethod
    def positive_amount(cls, value):
        return abs(Decimal(str(value)))
