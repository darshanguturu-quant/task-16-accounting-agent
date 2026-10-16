"""Chart of Accounts manager and balance calculator."""

from typing import Dict, List, Optional
from src.config import DEFAULT_COA, NORMAL_BALANCES
from src.models.account import Account
from src.ledger.db import AccountingDB


class ChartOfAccounts:
    """Manages account hierarchies, normal balances, and ledger reconciliation."""

    def __init__(self, db: AccountingDB):
        self.db = db
        self.ensure_default_accounts()

    def ensure_default_accounts(self) -> None:
        """Seed database with standard Chart of Accounts if empty."""
        existing = self.db.list_accounts()
        if not existing:
            for item in DEFAULT_COA:
                acc = Account(
                    code=item["code"],
                    name=item["name"],
                    type=item["type"],
                    normal_balance=NORMAL_BALANCES.get(item["type"], "DEBIT"),
                    balance=0.0,
                    description=item.get("description", ""),
                )
                self.db.insert_account(acc)

    def get_account(self, code: str) -> Optional[Account]:
        return self.db.get_account(code)

    def list_accounts(self) -> List[Account]:
        return self.db.list_accounts()

    def recalculate_all_balances(self) -> None:
        """Recalculate balances for all accounts by aggregating posted journal legs."""
        accounts = self.list_accounts()
        entries = self.db.list_journal_entries()

        # Tally debits and credits per account code
        debits: Dict[str, float] = {}
        credits: Dict[str, float] = {}

        for e in entries:
            if e.status != "POSTED":
                continue
            for leg in e.legs:
                debits[leg.account_code] = debits.get(leg.account_code, 0.0) + leg.debit
                credits[leg.account_code] = credits.get(leg.account_code, 0.0) + leg.credit

        for acc in accounts:
            tot_deb = debits.get(acc.code, 0.0)
            tot_cred = credits.get(acc.code, 0.0)

            if acc.normal_balance == "DEBIT":
                bal = tot_deb - tot_cred
            else:
                bal = tot_cred - tot_deb

            self.db.update_account_balance(acc.code, round(bal, 2))
