"""Bank statement parser supporting CSV and JSON/Plaid formats."""

import csv
import json
import secrets
from pathlib import Path
from typing import List, Union
from src.models.transaction import BankTransaction
from src.guardrails.dedup_guard import DedupGuard


class StatementParser:
    """Parses diverse bank statement and API feed exports into normalized BankTransaction objects."""

    @classmethod
    def parse_csv(cls, file_path: Path, account_id: str = "1010") -> List[BankTransaction]:
        """Parse standard CSV bank statement."""
        path = Path(file_path).resolve()
        transactions: List[BankTransaction] = []

        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f)
            # Normalize field names to lowercase
            for idx, row in enumerate(reader, start=1):
                clean_row = {k.strip().lower(): v.strip() for k, v in row.items() if k}

                date = clean_row.get("date", "2026-10-15")
                desc = clean_row.get("description") or clean_row.get("memo") or clean_row.get("payee") or "Transaction"
                payee = clean_row.get("payee") or desc

                # Amount parsing
                amt_str = clean_row.get("amount") or "0.0"
                # Remove dollar signs and commas
                clean_amt = amt_str.replace("$", "").replace(",", "")
                try:
                    amount = float(clean_amt)
                except ValueError:
                    amount = 0.0

                tx_id = clean_row.get("transaction_id") or clean_row.get("id") or f"TX-CSV-{secrets.token_hex(4).upper()}"

                tx = BankTransaction(
                    transaction_id=tx_id,
                    account_id=account_id,
                    date=date,
                    amount=amount,
                    payee=payee,
                    raw_description=desc,
                )
                DedupGuard.assign_fingerprint(tx)
                transactions.append(tx)

        return transactions

    @classmethod
    def parse_json(cls, source: Union[Path, str], account_id: str = "1010") -> List[BankTransaction]:
        """Parse JSON Plaid or Open Banking transactions feed."""
        if isinstance(source, Path) or (isinstance(source, str) and Path(source).exists()):
            with open(source, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = json.loads(source)

        items = data.get("transactions", data) if isinstance(data, dict) else data
        transactions: List[BankTransaction] = []

        for item in items:
            date = item.get("date", "2026-10-15")
            payee = item.get("merchant_name") or item.get("name") or "Payee"
            desc = item.get("name") or payee
            # In Plaid, positive amounts often represent debits/outflows, normalize so expenses are negative
            amt = float(item.get("amount", 0.0))
            if item.get("is_expense", True) and amt > 0:
                amount = -amt
            else:
                amount = amt

            tx_id = item.get("transaction_id") or f"TX-JSON-{secrets.token_hex(4).upper()}"

            tx = BankTransaction(
                transaction_id=tx_id,
                account_id=item.get("account_id", account_id),
                date=date,
                amount=amount,
                payee=payee,
                raw_description=desc,
            )
            DedupGuard.assign_fingerprint(tx)
            transactions.append(tx)

        return transactions
