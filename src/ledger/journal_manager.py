"""Journal entry processor enforcing double-entry invariants and atomic posting."""

from datetime import datetime, timezone
from typing import List, Optional
from src.models.journal import JournalEntry, JournalLeg
from src.guardrails.balance_guard import BalanceGuard, UnbalancedJournalEntryError
from src.ledger.db import AccountingDB
from src.ledger.coa import ChartOfAccounts


class InvalidAccountCodeError(Exception):
    """Raised when a journal leg references an unknown account code."""
    pass


class JournalManager:
    """Validates, posts, and reverses double-entry journal entries."""

    def __init__(self, db: AccountingDB, coa: ChartOfAccounts):
        self.db = db
        self.coa = coa

    def post_journal_entry(self, entry: JournalEntry) -> JournalEntry:
        """Validate and post a double-entry journal transaction."""
        # 1. Enforce Double-Entry Invariant Guard
        BalanceGuard.validate_journal_entry(entry)

        # 2. Validate all accounts exist in Chart of Accounts
        for leg in entry.legs:
            acc = self.coa.get_account(leg.account_code)
            if not acc:
                raise InvalidAccountCodeError(
                    f"Journal entry '{entry.entry_id}' rejected: Account code '{leg.account_code}' does not exist in COA."
                )

        # 3. Save to database
        entry.status = "POSTED"
        self.db.insert_journal_entry(entry)

        # 4. Atomically recalculate all account balances
        self.coa.recalculate_all_balances()

        return entry

    def reverse_journal_entry(self, original_entry_id: str, memo: Optional[str] = None) -> JournalEntry:
        """Create a reversing journal entry flipping all debits and credits."""
        entries = self.db.list_journal_entries()
        orig = next((e for e in entries if e.entry_id == original_entry_id), None)
        if not orig:
            raise ValueError(f"Journal entry '{original_entry_id}' not found.")

        # Invert debits and credits
        rev_legs = []
        for leg in orig.legs:
            rev_legs.append(JournalLeg(
                account_code=leg.account_code,
                debit=leg.credit,  # swap
                credit=leg.debit,  # swap
                description=f"Reversal of {leg.description or orig.entry_id}",
            ))

        now_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        rev_id = f"REV-{orig.entry_id}"
        rev_memo = memo or f"Correction / Reversal of entry {orig.entry_id} ({orig.memo})"

        rev_entry = JournalEntry(
            entry_id=rev_id,
            date=now_date,
            memo=rev_memo,
            reference=orig.entry_id,
            status="POSTED",
            legs=rev_legs,
        )

        return self.post_journal_entry(rev_entry)
