"""Tests for bank feeds parsing and connector deduplication."""

from pathlib import Path
from src.banking.statement_parser import StatementParser
from src.banking.connector import BankingConnector
from src.config import STATEMENTS_DIR


def test_statement_parser_csv():
    csv_file = STATEMENTS_DIR / "checking_statement.csv"
    txs = StatementParser.parse_csv(csv_file, account_id="1010")
    assert len(txs) >= 4
    for tx in txs:
        assert tx.account_id == "1010"
        assert len(tx.fingerprint) == 64


def test_statement_parser_json():
    json_file = STATEMENTS_DIR / "plaid_feed.json"
    txs = StatementParser.parse_json(json_file, account_id="1010")
    assert len(txs) >= 2


def test_banking_connector_deduplication(temp_db):
    db = temp_db["db"]
    connector = BankingConnector(db)
    csv_file = STATEMENTS_DIR / "checking_statement.csv"

    # First ingestion: all should be inserted
    res1 = connector.ingest_statement(csv_file, account_id="1010")
    assert res1["inserted"] > 0
    assert res1["duplicates_skipped"] == 0

    # Second ingestion of the exact same statement: 0 inserted, all skipped as duplicates!
    res2 = connector.ingest_statement(csv_file, account_id="1010")
    assert res2["inserted"] == 0
    assert res2["duplicates_skipped"] == res1["total_processed"]
