"""Tests for bank feed reconciliation."""

from src.models.transaction import BankTransaction
from src.agent.categorizer import ExpenseCategorizer
from src.reconciliation.reconciler import BankReconciler


def test_bank_reconciliation_zero_variance(temp_db):
    db = temp_db["db"]
    coa = temp_db["coa"]
    jm = temp_db["jm"]

    # Initial cash $10,000
    from src.models.journal import JournalLeg, JournalEntry
    init_entry = JournalEntry(
        entry_id="JE-REC-INIT",
        date="2026-10-01",
        memo="Initial Cash",
        legs=[
            JournalLeg(account_code="1010", debit=10000.0, credit=0.0),
            JournalLeg(account_code="3010", debit=0.0, credit=10000.0),
        ],
    )
    jm.post_journal_entry(init_entry)

    # Ingest 2 transactions
    tx1 = BankTransaction(transaction_id="TX-R1", account_id="1010", date="2026-10-02", amount=5000.0, payee="Customer", raw_description="Subscription")
    tx2 = BankTransaction(transaction_id="TX-R2", account_id="1010", date="2026-10-03", amount=-1500.0, payee="Amazon Web Services", raw_description="AWS")
    db.insert_bank_transaction(tx1)
    db.insert_bank_transaction(tx2)

    # Categorize and post
    cat = ExpenseCategorizer(db, journal_mgr=jm)
    cat.categorize_and_post_all()

    # Checking GL balance: $10,000 + $5,000 - $1,500 = $13,500.00
    reconciler = BankReconciler(db, coa)
    report = reconciler.reconcile_account("1010", statement_ending_balance=13500.0, statement_date="2026-10-15")

    assert report.status == "RECONCILED"
    assert report.unreconciled_variance == 0.0
    assert report.matched_transactions_count == 2
