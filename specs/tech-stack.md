# Technology Stack Specification
## Task 16: Autonomous Accounting Agent & Banking Expense Engine

---

## 1. Core Runtime & Language
- **Language**: Python 3.12+ (Standard Windows/Linux/macOS runtime).
- **Architecture**: Modular, local-first double-entry ledger with agentic reasoning.

---

## 2. Key Libraries & Dependencies

| Component | Technology | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Data Modeling** | `pydantic` | $\ge 2.7.0$ | Strict schemas for transactions, accounts, journal entries, statements. |
| **Relational Storage** | `sqlite3` | Stdlib | ACID compliant embedded relational database for general ledger and feeds. |
| **CLI & Terminal UX** | `typer` | $\ge 0.12.0$ | Ergonomic command-line subcommands with auto-generated help. |
| **Rich Formatting** | `rich` | $\ge 13.7.0$ | Financial tables, balance sheet displays, audit panels, and color highlights. |
| **Configuration** | `pyyaml` | $\ge 6.0.1$ | System configuration, chart of accounts mappings, and `run.yaml`. |
| **Cryptographic Integrity**| `hashlib` | Stdlib | SHA-256 transaction fingerprinting for idempotent deduplication. |
| **Testing** | `pytest`, `pytest-cov` | $\ge 8.0.0$ | Unit, invariant, reconciliation, and CLI testing. |

---

## 3. Storage & Database Schema
- **Database**: SQLite file at `data/accounting.db`.
- **Tables**:
  - `accounts`: Account code, name, type (ASSET, LIABILITY, EQUITY, REVENUE, EXPENSE), balance.
  - `bank_transactions`: Transaction ID, account_id, date, amount, payee, raw_description, fingerprint, status.
  - `journal_entries`: Entry ID, timestamp, memo, reference, status.
  - `journal_legs`: Leg ID, entry_id, account_code, debit_amount, credit_amount.
  - `reconciliations`: Reconciliation ID, bank_account_id, statement_date, statement_balance, book_balance, status.

---

## 4. Architectural Constraints
- **Zero Cloud Network Egress**: Runs completely offline; banking APIs are fully simulated or read from local statement exports.
- **Strict Invariant Enforcement**: Transactions that violate double-entry debit-equals-credit are aborted at database transaction level.
- **Idempotent Ingestion**: Re-ingesting the same bank statement feed or API payload produces zero duplicate entries.
