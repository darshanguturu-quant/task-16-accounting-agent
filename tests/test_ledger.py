"""Tests for double-entry ledger, Chart of Accounts, and journal entries."""

import pytest
from src.models.journal import JournalLeg, JournalEntry
from src.ledger.journal_manager import InvalidAccountCodeError


def test_chart_of_accounts_initialization(temp_db):
    coa = temp_db["coa"]
    accounts = coa.list_accounts()
    assert len(accounts) >= 15
    checking = coa.get_account("1010")
    assert checking is not None
    assert checking.name == "Corporate Checking"


def test_post_journal_entry_and_recalculate_balances(temp_db):
    jm = temp_db["jm"]
    coa = temp_db["coa"]

    # Entry 1: Fund $50,000 cash from owner equity
    entry1 = JournalEntry(
        entry_id="JE-001",
        date="2026-10-01",
        memo="Seed funding",
        legs=[
            JournalLeg(account_code="1010", debit=50000.0, credit=0.0),
            JournalLeg(account_code="3010", debit=0.0, credit=50000.0),
        ],
    )
    jm.post_journal_entry(entry1)

    checking = coa.get_account("1010")
    equity = coa.get_account("3010")
    assert checking.balance == 50000.0
    assert equity.balance == 50000.0

    # Entry 2: Buy $2,000 AWS hosting with cash
    entry2 = JournalEntry(
        entry_id="JE-002",
        date="2026-10-02",
        memo="AWS Hosting",
        legs=[
            JournalLeg(account_code="5010", debit=2000.0, credit=0.0),
            JournalLeg(account_code="1010", debit=0.0, credit=2000.0),
        ],
    )
    jm.post_journal_entry(entry2)

    checking_after = coa.get_account("1010")
    cogs = coa.get_account("5010")
    assert checking_after.balance == 48000.0
    assert cogs.balance == 2000.0


def test_reject_unknown_account_code(temp_db):
    jm = temp_db["jm"]
    bad_entry = JournalEntry(
        entry_id="JE-BAD",
        date="2026-10-01",
        memo="Bad account",
        legs=[
            JournalLeg(account_code="9999", debit=500.0, credit=0.0),  # non-existent
            JournalLeg(account_code="1010", debit=0.0, credit=500.0),
        ],
    )
    with pytest.raises(InvalidAccountCodeError):
        jm.post_journal_entry(bad_entry)


def test_reversing_journal_entry(temp_db):
    jm = temp_db["jm"]
    coa = temp_db["coa"]

    entry = JournalEntry(
        entry_id="JE-REV-ORIG",
        date="2026-10-01",
        memo="Temporary Expense",
        legs=[
            JournalLeg(account_code="6010", debit=500.0, credit=0.0),
            JournalLeg(account_code="1010", debit=0.0, credit=500.0),
        ],
    )
    jm.post_journal_entry(entry)
    assert coa.get_account("6010").balance == 500.0

    # Post reversal
    rev = jm.reverse_journal_entry("JE-REV-ORIG")
    assert rev.status == "POSTED"
    assert coa.get_account("6010").balance == 0.0
    assert coa.get_account("1010").balance == 0.0
