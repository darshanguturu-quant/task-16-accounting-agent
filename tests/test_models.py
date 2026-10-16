"""Tests for data models."""

from src.models.account import Account
from src.models.transaction import BankTransaction
from src.models.journal import JournalLeg, JournalEntry
from src.models.report import TrialBalanceEntry, FinancialStatementReport


def test_account_model():
    acc = Account(code="1010", name="Checking", type="ASSET", normal_balance="DEBIT", balance=5000.0)
    assert acc.is_debit_normal() is True
    assert acc.balance == 5000.0


def test_bank_transaction_model():
    tx = BankTransaction(
        transaction_id="TX-01",
        account_id="1010",
        date="2026-10-15",
        amount=-150.0,
        payee="Uber",
        raw_description="Uber Trip",
    )
    assert tx.is_expense() is True
    assert tx.abs_amount() == 150.0


def test_journal_entry_balance_logic():
    legs = [
        JournalLeg(account_code="6010", debit=100.0, credit=0.0),
        JournalLeg(account_code="1010", debit=0.0, credit=100.0),
    ]
    je = JournalEntry(entry_id="JE-01", date="2026-10-15", memo="Software", legs=legs)
    assert je.total_debit() == 100.0
    assert je.total_credit() == 100.0
    assert je.is_balanced() is True

    # Unbalanced entry
    unbalanced_legs = [
        JournalLeg(account_code="6010", debit=100.0, credit=0.0),
        JournalLeg(account_code="1010", debit=0.0, credit=90.0),
    ]
    bad_je = JournalEntry(entry_id="JE-02", date="2026-10-15", memo="Bad", legs=unbalanced_legs)
    assert bad_je.is_balanced() is False
