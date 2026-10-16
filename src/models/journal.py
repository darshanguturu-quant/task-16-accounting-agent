"""General ledger journal entry and leg models."""

from typing import List, Optional
from pydantic import BaseModel, Field


class JournalLeg(BaseModel):
    """A single debit or credit split within a double-entry journal transaction."""
    account_code: str
    debit: float = 0.0
    credit: float = 0.0
    description: Optional[str] = None


class JournalEntry(BaseModel):
    """A balanced double-entry accounting transaction."""
    entry_id: str
    date: str  # YYYY-MM-DD
    memo: str
    reference: Optional[str] = None
    status: str = "POSTED"  # DRAFT, POSTED, REVERSED
    legs: List[JournalLeg] = Field(default_factory=list)

    def total_debit(self) -> float:
        return sum(leg.debit for leg in self.legs)

    def total_credit(self) -> float:
        return sum(leg.credit for leg in self.legs)

    def is_balanced(self) -> bool:
        return len(self.legs) >= 2 and abs(self.total_debit() - self.total_credit()) < 0.001
