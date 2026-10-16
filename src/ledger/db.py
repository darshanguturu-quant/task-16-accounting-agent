"""Embedded SQLite database layer for general ledger, transactions, and audit records."""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional
from src.config import DB_PATH
from src.models.account import Account
from src.models.transaction import BankTransaction
from src.models.journal import JournalLeg, JournalEntry


from contextlib import contextmanager

class AccountingDB:
    """Manages SQLite schema and ACID transactional storage."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.get_connection() as conn:
            # 1. Accounts
            conn.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    code TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    normal_balance TEXT NOT NULL,
                    balance REAL DEFAULT 0.0,
                    description TEXT
                );
            """)

            # 2. Bank Transactions
            conn.execute("""
                CREATE TABLE IF NOT EXISTS bank_transactions (
                    transaction_id TEXT PRIMARY KEY,
                    account_id TEXT NOT NULL,
                    date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    payee TEXT NOT NULL,
                    raw_description TEXT NOT NULL,
                    fingerprint TEXT UNIQUE NOT NULL,
                    category_code TEXT,
                    is_reconciled INTEGER DEFAULT 0,
                    anomaly_flags TEXT
                );
            """)

            # 3. Journal Entries
            conn.execute("""
                CREATE TABLE IF NOT EXISTS journal_entries (
                    entry_id TEXT PRIMARY KEY,
                    date TEXT NOT NULL,
                    memo TEXT NOT NULL,
                    reference TEXT,
                    status TEXT DEFAULT 'POSTED'
                );
            """)

            # 4. Journal Legs
            conn.execute("""
                CREATE TABLE IF NOT EXISTS journal_legs (
                    leg_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_id TEXT NOT NULL,
                    account_code TEXT NOT NULL,
                    debit REAL DEFAULT 0.0,
                    credit REAL DEFAULT 0.0,
                    description TEXT,
                    FOREIGN KEY (entry_id) REFERENCES journal_entries(entry_id) ON DELETE CASCADE,
                    FOREIGN KEY (account_code) REFERENCES accounts(code)
                );
            """)

            # 5. Reconciliations
            conn.execute("""
                CREATE TABLE IF NOT EXISTS reconciliations (
                    rec_id TEXT PRIMARY KEY,
                    bank_account_id TEXT NOT NULL,
                    statement_date TEXT NOT NULL,
                    statement_balance REAL NOT NULL,
                    book_balance REAL NOT NULL,
                    reconciled_balance REAL NOT NULL,
                    variance REAL NOT NULL,
                    status TEXT NOT NULL
                );
            """)

            conn.commit()

    # --- Account Methods ---
    def insert_account(self, acc: Account) -> None:
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO accounts (code, name, type, normal_balance, balance, description)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (acc.code, acc.name, acc.type, acc.normal_balance, acc.balance, acc.description))
            conn.commit()

    def get_account(self, code: str) -> Optional[Account]:
        with self.get_connection() as conn:
            row = conn.execute("SELECT * FROM accounts WHERE code = ?;", (code,)).fetchone()
            if row:
                return Account(**dict(row))
            return None

    def list_accounts(self) -> List[Account]:
        with self.get_connection() as conn:
            rows = conn.execute("SELECT * FROM accounts ORDER BY code ASC;").fetchall()
            return [Account(**dict(r)) for r in rows]

    def update_account_balance(self, code: str, new_balance: float) -> None:
        with self.get_connection() as conn:
            conn.execute("UPDATE accounts SET balance = ? WHERE code = ?;", (new_balance, code))
            conn.commit()

    # --- Bank Transaction Methods ---
    def insert_bank_transaction(self, tx: BankTransaction) -> bool:
        """Insert bank transaction if not duplicate. Return True if inserted, False if skipped."""
        if not tx.fingerprint:
            from src.guardrails.dedup_guard import DedupGuard
            DedupGuard.assign_fingerprint(tx)
        flags_json = json.dumps(tx.anomaly_flags)
        with self.get_connection() as conn:
            try:
                conn.execute("""
                    INSERT INTO bank_transactions (
                        transaction_id, account_id, date, amount, payee,
                        raw_description, fingerprint, category_code, is_reconciled, anomaly_flags
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    tx.transaction_id, tx.account_id, tx.date, tx.amount, tx.payee,
                    tx.raw_description, tx.fingerprint, tx.category_code,
                    1 if tx.is_reconciled else 0, flags_json
                ))
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                # Duplicate fingerprint or transaction_id
                return False

    def list_bank_transactions(self, account_id: Optional[str] = None) -> List[BankTransaction]:
        with self.get_connection() as conn:
            if account_id:
                rows = conn.execute(
                    "SELECT * FROM bank_transactions WHERE account_id = ? ORDER BY date DESC;",
                    (account_id,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM bank_transactions ORDER BY date DESC;").fetchall()

            results = []
            for r in rows:
                d = dict(r)
                d["is_reconciled"] = bool(d["is_reconciled"])
                d["anomaly_flags"] = json.loads(d["anomaly_flags"]) if d["anomaly_flags"] else []
                results.append(BankTransaction(**d))
            return results

    def update_transaction_category(self, transaction_id: str, category_code: str) -> None:
        with self.get_connection() as conn:
            conn.execute(
                "UPDATE bank_transactions SET category_code = ? WHERE transaction_id = ?;",
                (category_code, transaction_id)
            )
            conn.commit()

    def mark_transaction_reconciled(self, transaction_id: str) -> None:
        with self.get_connection() as conn:
            conn.execute("UPDATE bank_transactions SET is_reconciled = 1 WHERE transaction_id = ?;", (transaction_id,))
            conn.commit()

    # --- Journal Entry Methods ---
    def insert_journal_entry(self, entry: JournalEntry) -> None:
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO journal_entries (entry_id, date, memo, reference, status)
                VALUES (?, ?, ?, ?, ?);
            """, (entry.entry_id, entry.date, entry.memo, entry.reference, entry.status))

            conn.execute("DELETE FROM journal_legs WHERE entry_id = ?;", (entry.entry_id,))

            for leg in entry.legs:
                conn.execute("""
                    INSERT INTO journal_legs (entry_id, account_code, debit, credit, description)
                    VALUES (?, ?, ?, ?, ?);
                """, (entry.entry_id, leg.account_code, leg.debit, leg.credit, leg.description))

            conn.commit()

    def list_journal_entries(self) -> List[JournalEntry]:
        with self.get_connection() as conn:
            entry_rows = conn.execute("SELECT * FROM journal_entries ORDER BY date DESC;").fetchall()
            results = []
            for er in entry_rows:
                e_dict = dict(er)
                leg_rows = conn.execute(
                    "SELECT account_code, debit, credit, description FROM journal_legs WHERE entry_id = ?;",
                    (e_dict["entry_id"],)
                ).fetchall()
                legs = [JournalLeg(**dict(lr)) for lr in leg_rows]
                e_dict["legs"] = legs
                results.append(JournalEntry(**e_dict))
            return results
