"""Banking sync connector for ingestion and deduplication."""

from pathlib import Path
from typing import Dict, List, Optional
from src.models.transaction import BankTransaction
from src.banking.statement_parser import StatementParser
from src.ledger.db import AccountingDB


class BankingConnector:
    """Connects to bank statement files and API feeds to ingest transactions idempotently."""

    def __init__(self, db: AccountingDB):
        self.db = db

    def ingest_statement(self, file_path: Path, account_id: str = "1010") -> Dict[str, int]:
        """Ingest transactions from CSV or JSON file into the database."""
        path = Path(file_path).resolve()
        if path.suffix.lower() == ".json":
            txs = StatementParser.parse_json(path, account_id=account_id)
        else:
            txs = StatementParser.parse_csv(path, account_id=account_id)

        return self.ingest_transactions(txs)

    def ingest_transactions(self, transactions: List[BankTransaction]) -> Dict[str, int]:
        """Insert list of transactions, deduplicating via SHA-256 fingerprints."""
        inserted = 0
        duplicates = 0

        for tx in transactions:
            success = self.db.insert_bank_transaction(tx)
            if success:
                inserted += 1
            else:
                duplicates += 1

        return {
            "total_processed": len(transactions),
            "inserted": inserted,
            "duplicates_skipped": duplicates,
        }
