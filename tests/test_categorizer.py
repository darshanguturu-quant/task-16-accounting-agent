"""Tests for autonomous expense categorization and anomaly detection."""

from src.models.transaction import BankTransaction
from src.agent.categorizer import ExpenseCategorizer
from src.agent.anomaly_detector import AnomalyDetector


def test_expense_categorizer_rules(temp_db):
    db = temp_db["db"]
    jm = temp_db["jm"]
    cat = ExpenseCategorizer(db, journal_mgr=jm)

    # Cloud COGS
    assert cat.classify("Amazon Web Services Invoice") == "5010"
    assert cat.classify("Google Cloud Platform compute") == "5010"

    # Software SaaS OpEx
    assert cat.classify("GitHub Enterprise Cloud") == "6010"
    assert cat.classify("Slack Technologies monthly") == "6010"

    # Payroll
    assert cat.classify("Gusto Payroll direct deposit") == "6020"

    # Travel & Meals
    assert cat.classify("Delta Airlines flight SFO-JFK") == "6030"
    assert cat.classify("DoorDash dinner") == "6030"

    # Revenue
    assert cat.classify("Subscription payment from customer", is_inflow=True) == "4010"


def test_categorize_creates_balanced_journal_entry(temp_db):
    db = temp_db["db"]
    jm = temp_db["jm"]
    cat = ExpenseCategorizer(db, journal_mgr=jm)

    tx = BankTransaction(
        transaction_id="TX-CAT-1",
        account_id="1010",
        date="2026-10-15",
        amount=-1200.0,
        payee="Amazon Web Services",
        raw_description="AWS Cloud Hosting",
    )

    je = cat.create_journal_entry(tx)
    assert je.is_balanced() is True
    assert je.total_debit() == 1200.0
    assert je.total_credit() == 1200.0

    # Ensure posted cleanly
    jm.post_journal_entry(je)
    assert temp_db["coa"].get_account("5010").balance == 1200.0


def test_anomaly_detector_catches_duplicate_and_spike(temp_db):
    db = temp_db["db"]
    detector = AnomalyDetector(db)

    tx1 = BankTransaction(transaction_id="TX-A1", account_id="2020", date="2026-10-01", amount=-250.0, payee="GitHub", raw_description="GitHub")
    tx2 = BankTransaction(transaction_id="TX-A2", account_id="2020", date="2026-10-03", amount=-250.0, payee="GitHub", raw_description="GitHub Duplicate")
    # Weekend transaction (2026-10-10 is Saturday)
    tx3 = BankTransaction(transaction_id="TX-A3", account_id="2020", date="2026-10-10", amount=-80.0, payee="Uber", raw_description="Uber Trip")

    db.insert_bank_transaction(tx1)
    db.insert_bank_transaction(tx2)
    db.insert_bank_transaction(tx3)

    anomalies = detector.scan_anomalies()
    assert len(anomalies) >= 2

    # Check for duplicate flag
    assert any("SUSPECTED_DUPLICATE" in flag for tx in anomalies for flag in tx.anomaly_flags)
    # Check for weekend flag
    assert any("WEEKEND_CHARGE" in flag for tx in anomalies for flag in tx.anomaly_flags)
