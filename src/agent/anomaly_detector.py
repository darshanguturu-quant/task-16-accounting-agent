"""Anomaly, duplicate charge, and policy violation detection engine."""

from datetime import datetime
from typing import Dict, List
from src.models.transaction import BankTransaction
from src.guardrails.policy_guard import PolicyGuard
from src.ledger.db import AccountingDB


class AnomalyDetector:
    """Detects duplicate charges, unusual spending spikes, and policy violations."""

    def __init__(self, db: AccountingDB):
        self.db = db

    def scan_anomalies(self) -> List[BankTransaction]:
        """Scan all transactions in the database and return flagged anomalies."""
        transactions = self.db.list_bank_transactions()
        flagged: List[BankTransaction] = []

        # 1. Group by payee to compute average spending
        payee_amounts: Dict[str, List[float]] = {}
        for tx in transactions:
            if tx.is_expense():
                payee_amounts.setdefault(tx.payee.lower(), []).append(tx.abs_amount())

        # 2. Check each transaction
        for idx, tx in enumerate(transactions):
            tx.anomaly_flags.clear()

            # Rule A: Policy Guard Check
            PolicyGuard.inspect_transaction(tx)

            # Rule B: Weekend Expense Check
            try:
                dt = datetime.strptime(tx.date, "%Y-%m-%d")
                if dt.weekday() in (5, 6):  # Saturday or Sunday
                    tx.anomaly_flags.append(f"WEEKEND_CHARGE: Transaction occurred on {dt.strftime('%A')}.")
            except ValueError:
                pass

            # Rule C: Duplicate charge check within list
            for other_idx, other in enumerate(transactions):
                if idx != other_idx and tx.payee.lower() == other.payee.lower() and abs(tx.amount - other.amount) < 0.01:
                    try:
                        d1 = datetime.strptime(tx.date, "%Y-%m-%d")
                        d2 = datetime.strptime(other.date, "%Y-%m-%d")
                        diff_days = abs((d1 - d2).days)
                        if diff_days <= 7:
                            flag = f"SUSPECTED_DUPLICATE: Identical amount ${tx.abs_amount():,.2f} to '{tx.payee}' on {other.date} (within {diff_days} days)."
                            if flag not in tx.anomaly_flags:
                                tx.anomaly_flags.append(flag)
                    except ValueError:
                        pass

            # Rule D: Spending Spike check (> 2.5x vendor average when at least 2 historical transactions)
            history = payee_amounts.get(tx.payee.lower(), [])
            if len(history) >= 2:
                avg_spend = sum(history) / len(history)
                if tx.abs_amount() > 2.5 * avg_spend and tx.abs_amount() > 500.0:
                    tx.anomaly_flags.append(
                        f"SPENDING_SPIKE: Amount ${tx.abs_amount():,.2f} is significantly higher than vendor average (${avg_spend:,.2f})."
                    )

            if tx.anomaly_flags:
                flagged.append(tx)

        return flagged
