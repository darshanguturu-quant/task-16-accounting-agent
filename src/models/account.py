"""Chart of Accounts data model."""

from pydantic import BaseModel, Field
from src.config import NORMAL_BALANCES, TYPE_EXPENSE


class Account(BaseModel):
    """An account in the double-entry Chart of Accounts."""
    code: str
    name: str
    type: str  # ASSET, LIABILITY, EQUITY, REVENUE, EXPENSE
    normal_balance: str = "DEBIT"
    balance: float = 0.0
    description: str = ""

    def is_debit_normal(self) -> bool:
        return self.normal_balance == "DEBIT"
