"""Tests for accounting and security guardrails."""

from pathlib import Path
import pytest
from src.guardrails.balance_guard import BalanceGuard, UnbalancedJournalEntryError
from src.guardrails.dedup_guard import DedupGuard
from src.guardrails.policy_guard import PolicyGuard
from src.guardrails.path_guard import PathGuard
from src.models.journal import JournalLeg, JournalEntry
from src.models.transaction import BankTransaction


def test_balance_guard_rejects_imbalance():
    # Only 1 leg
    single_leg = [JournalLeg(account_code="1010", debit=100.0, credit=0.0)]
    bad_entry1 = JournalEntry(entry_id="BAD-01", date="2026-10-15", memo="Single", legs=single_leg)
    with pytest.raises(UnbalancedJournalEntryError):
        BalanceGuard.validate_journal_entry(bad_entry1)

    # Imbalance: $100 debit vs $80 credit
    imbalanced_legs = [
        JournalLeg(account_code="6010", debit=100.0, credit=0.0),
        JournalLeg(account_code="1010", debit=0.0, credit=80.0),
    ]
    bad_entry2 = JournalEntry(entry_id="BAD-02", date="2026-10-15", memo="Imbalanced", legs=imbalanced_legs)
    with pytest.raises(UnbalancedJournalEntryError):
        BalanceGuard.validate_journal_entry(bad_entry2)


def test_dedup_guard_fingerprint():
    fp1 = DedupGuard.compute_fingerprint("1010", "2026-10-15", -50.0, "AWS Cloud")
    fp2 = DedupGuard.compute_fingerprint("1010", "2026-10-15", -50.0, "aws cloud ")
    assert fp1 == fp2  # Case & whitespace insensitive

    fp3 = DedupGuard.compute_fingerprint("1010", "2026-10-15", -60.0, "AWS Cloud")
    assert fp1 != fp3


def test_policy_guard_flags_large_expense():
    tx = BankTransaction(
        transaction_id="TX-POL-1",
        account_id="1010",
        date="2026-10-15",
        amount=-8000.0,
        payee="Big Vendor",
        raw_description="Big Consulting",
    )
    PolicyGuard.inspect_transaction(tx)
    assert any("HIGH_VALUE_THRESHOLD" in flag for flag in tx.anomaly_flags)


def test_path_guard(tmp_path: Path):
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    guard = PathGuard(sandbox)

    safe = sandbox / "export.csv"
    assert guard.is_safe(safe) is True

    unsafe = tmp_path / "outside.csv"
    assert guard.is_safe(unsafe) is False
