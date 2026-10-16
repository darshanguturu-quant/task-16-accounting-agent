"""Expense policy compliance and spending threshold guardrail."""

from src.config import MAX_UNAPPROVED_EXPENSE
from src.models.transaction import BankTransaction


class PolicyGuard:
    """Enforces corporate spending limits and flags compliance exceptions."""

    @staticmethod
    def inspect_transaction(tx: BankTransaction) -> BankTransaction:
        """Evaluate spending rules and tag any policy flags."""
        abs_val = tx.abs_amount()

        # Rule 1: High value expense requiring executive review
        if tx.is_expense() and abs_val >= MAX_UNAPPROVED_EXPENSE:
            flag = f"HIGH_VALUE_THRESHOLD: Expense of ${abs_val:,.2f} exceeds ${MAX_UNAPPROVED_EXPENSE:,.2f} limit."
            if flag not in tx.anomaly_flags:
                tx.anomaly_flags.append(flag)

        # Rule 2: Uncategorized expense over threshold
        if tx.is_expense() and abs_val > 500.0 and (not tx.category_code or tx.category_code == "6070"):
            flag = "UNSPECIFIED_LARGE_EXPENSE: Expense over $500 categorized in generic account."
            if flag not in tx.anomaly_flags:
                tx.anomaly_flags.append(flag)

        return tx
