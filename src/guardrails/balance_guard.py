"""Double-entry general ledger balance guardrail."""

from src.models.journal import JournalEntry


class UnbalancedJournalEntryError(Exception):
    """Raised when a journal entry debits do not equal credits."""
    pass


class BalanceGuard:
    """Enforces mathematical double-entry accounting equilibrium."""

    @staticmethod
    def validate_journal_entry(entry: JournalEntry) -> None:
        """Validate that entry has at least 2 legs and Debits == Credits."""
        if len(entry.legs) < 2:
            raise UnbalancedJournalEntryError(
                f"Journal entry '{entry.entry_id}' rejected: requires at least 2 legs (found {len(entry.legs)})."
            )

        total_deb = entry.total_debit()
        total_cred = entry.total_credit()

        if abs(total_deb - total_cred) >= 0.001:
            raise UnbalancedJournalEntryError(
                f"Double-entry violation in '{entry.entry_id}': Total Debits (${total_deb:,.2f}) "
                f"do not equal Total Credits (${total_cred:,.2f}). Imbalance: ${abs(total_deb - total_cred):,.2f}."
            )
