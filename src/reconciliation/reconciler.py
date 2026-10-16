"""Automated bank reconciliation engine matching feeds against general ledger."""

from typing import List
from src.models.report import ReconciliationReport
from src.ledger.db import AccountingDB
from src.ledger.coa import ChartOfAccounts


class BankReconciler:
    """Matches bank statement feeds against general ledger journal entries."""

    def __init__(self, db: AccountingDB, coa: ChartOfAccounts):
        self.db = db
        self.coa = coa

    def reconcile_account(
        self,
        bank_account_id: str,
        statement_ending_balance: float,
        statement_date: str = "2026-10-15",
    ) -> ReconciliationReport:
        """Execute automated bank reconciliation for a designated bank or credit card account."""
        # 1. Fetch current GL book balance
        acc = self.coa.get_account(bank_account_id)
        gl_balance = acc.balance if acc else 0.0

        # 2. Fetch raw bank transactions
        bank_txs = self.db.list_bank_transactions(account_id=bank_account_id)

        # 3. Fetch journal entries
        entries = self.db.list_journal_entries()
        gl_legs = []
        for e in entries:
            if e.status == "POSTED":
                for leg in e.legs:
                    if leg.account_code == bank_account_id:
                        gl_legs.append((e, leg))

        # 4. Match bank transactions against GL legs
        matched_count = 0
        unmatched_bank = 0

        for btx in bank_txs:
            # Check if matching journal leg exists
            has_match = False
            for e, leg in gl_legs:
                # In GL legs: if bank deposit (btx.amount > 0), leg.debit == btx.amount
                # if bank expense (btx.amount < 0), leg.credit == abs(btx.amount)
                expected_leg_amt = btx.amount if btx.amount > 0 else abs(btx.amount)
                leg_amt = leg.debit if btx.amount > 0 else leg.credit

                if abs(leg_amt - expected_leg_amt) < 0.01 and (e.reference == btx.transaction_id or e.date == btx.date):
                    has_match = True
                    break

            if has_match:
                matched_count += 1
                self.db.mark_transaction_reconciled(btx.transaction_id)
            else:
                unmatched_bank += 1

        unmatched_book = max(0, len(gl_legs) - matched_count)
        variance = abs(gl_balance - statement_ending_balance)
        status = "RECONCILED" if variance < 0.01 else "UNRESOLVED_DISCREPANCY"

        return ReconciliationReport(
            bank_account_id=bank_account_id,
            statement_date=statement_date,
            statement_ending_balance=round(statement_ending_balance, 2),
            gl_book_balance=round(gl_balance, 2),
            reconciled_balance=round(statement_ending_balance, 2),
            unreconciled_variance=round(variance, 2),
            matched_transactions_count=matched_count,
            unmatched_bank_items_count=unmatched_bank,
            unmatched_book_items_count=unmatched_book,
            status=status,
        )
