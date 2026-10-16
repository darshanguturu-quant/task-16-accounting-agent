"""Shared pytest fixtures for Autonomous Accounting Agent."""

from pathlib import Path
import pytest
from src.ledger.db import AccountingDB
from src.ledger.coa import ChartOfAccounts
from src.ledger.journal_manager import JournalManager


@pytest.fixture
def temp_db(tmp_path: Path):
    """Provides an isolated in-memory or temporary SQLite database."""
    db_file = tmp_path / "test_accounting.db"
    db = AccountingDB(db_path=db_file)
    coa = ChartOfAccounts(db)
    jm = JournalManager(db, coa)
    return {
        "db": db,
        "coa": coa,
        "jm": jm,
        "tmp_dir": tmp_path,
    }
