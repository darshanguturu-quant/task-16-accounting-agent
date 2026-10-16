"""Banking transaction deduplication guard using cryptographic fingerprints."""

import hashlib
from src.models.transaction import BankTransaction


class DuplicateTransactionError(Exception):
    """Raised when an identical banking transaction is re-ingested."""
    pass


class DedupGuard:
    """Computes and validates unique transaction fingerprints."""

    @staticmethod
    def compute_fingerprint(account_id: str, date: str, amount: float, description: str) -> str:
        """Generate deterministic SHA-256 fingerprint for a bank transaction."""
        normalized_desc = description.strip().lower()
        payload = f"{account_id}:{date}:{amount:.2f}:{normalized_desc}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @classmethod
    def assign_fingerprint(cls, tx: BankTransaction) -> BankTransaction:
        """Assign fingerprint to transaction if not already populated."""
        if not tx.fingerprint:
            tx.fingerprint = cls.compute_fingerprint(
                account_id=tx.account_id,
                date=tx.date,
                amount=tx.amount,
                description=tx.raw_description,
            )
        return tx
