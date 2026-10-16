"""Tests for financial statements and tax deductions."""

from src.models.journal import JournalLeg, JournalEntry
from src.reports.financial_statements import FinancialStatementGenerator


def test_financial_statement_generation(temp_db):
    jm = temp_db["jm"]
    coa = temp_db["coa"]

    # Post revenue of $20,000, COGS of $4,000, OpEx of $6,000
    jm.post_journal_entry(JournalEntry(
        entry_id="JE-REP-1",
        date="2026-10-01",
        memo="Revenue",
        legs=[
            JournalLeg(account_code="1010", debit=20000.0, credit=0.0),
            JournalLeg(account_code="4010", debit=0.0, credit=20000.0),
        ],
    ))

    jm.post_journal_entry(JournalEntry(
        entry_id="JE-REP-2",
        date="2026-10-02",
        memo="AWS Hosting",
        legs=[
            JournalLeg(account_code="5010", debit=4000.0, credit=0.0),
            JournalLeg(account_code="1010", debit=0.0, credit=4000.0),
        ],
    ))

    jm.post_journal_entry(JournalEntry(
        entry_id="JE-REP-3",
        date="2026-10-03",
        memo="Legal & Travel OpEx",
        legs=[
            JournalLeg(account_code="6050", debit=5000.0, credit=0.0),
            JournalLeg(account_code="6030", debit=1000.0, credit=0.0),
            JournalLeg(account_code="1010", debit=0.0, credit=6000.0),
        ],
    ))

    gen = FinancialStatementGenerator(coa)

    # 1. Trial Balance
    tb = gen.generate_trial_balance()
    assert tb.is_balanced is True
    assert tb.total_debits == tb.total_credits
    assert tb.total_debits == 20000.0

    # 2. Income Statement
    stmt = gen.generate_financial_statements()
    assert stmt.total_revenue == 20000.0
    assert stmt.total_cogs == 4000.0
    assert stmt.gross_profit == 16000.0
    assert stmt.operating_expenses == 6000.0
    assert stmt.net_income == 10000.0

    # 3. Balance Sheet Equilibrium
    assert stmt.is_balance_sheet_balanced is True
    assert stmt.total_assets == 10000.0  # Cash in Checking ($20k - $4k - $6k)
    assert stmt.total_equity == 10000.0  # Net Income retained

    # 4. Tax Schedule
    tax = gen.generate_tax_schedule()
    # 100% of $4k hosting + 100% of $5k legal + 50% of $1k travel/meals = $9,500
    assert tax["total_estimated_tax_deductions"] == 9500.0
