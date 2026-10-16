"""Financial statement and reporting data models."""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class TrialBalanceEntry(BaseModel):
    """An account balance row in a trial balance sheet."""
    account_code: str
    account_name: str
    account_type: str
    debit_balance: float = 0.0
    credit_balance: float = 0.0


class TrialBalanceReport(BaseModel):
    """Trial balance verifying total debits equal total credits."""
    as_of_date: str
    entries: List[TrialBalanceEntry] = Field(default_factory=list)
    total_debits: float = 0.0
    total_credits: float = 0.0
    is_balanced: bool = True


class FinancialStatementReport(BaseModel):
    """GAAP-style Income Statement (P&L) and Balance Sheet."""
    period_start: str
    period_end: str
    # Income Statement
    total_revenue: float = 0.0
    total_cogs: float = 0.0
    gross_profit: float = 0.0
    operating_expenses: float = 0.0
    net_income: float = 0.0
    revenue_breakdown: Dict[str, float] = Field(default_factory=dict)
    cogs_breakdown: Dict[str, float] = Field(default_factory=dict)
    opex_breakdown: Dict[str, float] = Field(default_factory=dict)
    # Balance Sheet
    total_assets: float = 0.0
    total_liabilities: float = 0.0
    total_equity: float = 0.0
    is_balance_sheet_balanced: bool = True


class ReconciliationReport(BaseModel):
    """Bank reconciliation summary report."""
    bank_account_id: str
    statement_date: str
    statement_ending_balance: float
    gl_book_balance: float
    reconciled_balance: float
    unreconciled_variance: float
    matched_transactions_count: int
    unmatched_bank_items_count: int
    unmatched_book_items_count: int
    status: str  # RECONCILED, UNRESOLVED_DISCREPANCY
