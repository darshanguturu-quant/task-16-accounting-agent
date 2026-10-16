"""Bank feed transaction model."""

from typing import List, Optional
from pydantic import BaseModel, Field


class BankTransaction(BaseModel):
    """A raw banking transaction ingested from feed or statement."""
    transaction_id: str
    account_id: str  # e.g. "1010" (Checking) or "2020" (Credit Card)
    date: str  # YYYY-MM-DD
    amount: float  # Negative for outflow/expense, positive for inflow/deposit
    payee: str
    raw_description: str
    fingerprint: str = ""
    category_code: Optional[str] = None
    is_reconciled: bool = False
    anomaly_flags: List[str] = Field(default_factory=list)

    def is_expense(self) -> bool:
        return self.amount < 0.0

    def abs_amount(self) -> float:
        return abs(self.amount)
