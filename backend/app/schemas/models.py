import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PartyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    ec_ref: str | None = Field(default=None, max_length=50)
    full_name: str | None = Field(default=None, max_length=200)
    is_accounting_unit: bool = False


class PartyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    ec_ref: str | None
    is_accounting_unit: bool


class MeOut(BaseModel):
    user_id: uuid.UUID
    email: str | None
    party: PartyOut | None


class BankStatus(BaseModel):
    mode: str  # "truelayer" | "demo"
    connected: bool
    last_synced_at: datetime | None
    transaction_count: int


class ConnectOut(BaseModel):
    redirect_url: str | None = None
    imported: int = 0


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    amount: Decimal
    currency: str
    description: str | None
    counterparty: str | None
    date: date
    ec_category: str | None
    category_source: str | None
    is_categorised: bool


class TransactionUpdate(BaseModel):
    ec_category: str | None = None
    counterparty: str | None = Field(default=None, max_length=200)


class ReturnCreate(BaseModel):
    period_start: date
    period_end: date


class ReturnFiled(BaseModel):
    ec_submission_ref: str | None = Field(default=None, max_length=100)


class ReportableDonation(BaseModel):
    transaction_id: uuid.UUID
    donor: str | None
    date: date
    amount: Decimal
    reason: str


class PermissibilityCheck(BaseModel):
    transaction_id: uuid.UUID
    donor: str | None
    date: date
    amount: Decimal
    issue: str


class SpendingLine(BaseModel):
    category: str | None
    label: str
    is_campaign: bool
    amount: Decimal
    count: int


class ReturnTotals(BaseModel):
    donations: Decimal
    membership_fees: Decimal
    other_income: Decimal
    expenditure: Decimal
    campaign_expenditure: Decimal


class ReturnPreview(BaseModel):
    party_name: str
    ec_ref: str | None
    period_start: date
    period_end: date
    due_date: date
    is_nil_return: bool
    reportable_donations: list[ReportableDonation]
    permissibility_checks: list[PermissibilityCheck]
    spending: list[SpendingLine]
    totals: ReturnTotals
    needs_review: int
    initial_threshold: Decimal
    subsequent_threshold: Decimal


class ReturnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    return_type: str
    period_start: date
    period_end: date
    status: str
    total_donations: Decimal | None
    total_expenditure: Decimal | None
    filed_at: datetime | None
    ec_submission_ref: str | None
    created_at: datetime


class ReturnDetail(ReturnOut):
    preview: ReturnPreview
