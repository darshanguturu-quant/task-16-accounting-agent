# Implementation Blueprint & Plan
## Task 16: Autonomous Accounting Agent & Banking Expense Engine

---

## 1. Directory Structure

```
task-16-accounting-agent/
├── data/
│   ├── accounting.db
│   └── sample_statements/
│       ├── checking_statement.csv
│       ├── credit_card_statement.csv
│       └── plaid_feed.json
├── docs/
│   └── README.md
├── specs/
│   ├── prd.md
│   ├── tech-stack.md
│   ├── architecture.md
│   ├── rules.md
│   ├── implementation.md
│   └── progress.md
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── account.py
│   │   ├── transaction.py
│   │   ├── journal.py
│   │   └── report.py
│   ├── guardrails/
│   │   ├── __init__.py
│   │   ├── balance_guard.py
│   │   ├── dedup_guard.py
│   │   ├── policy_guard.py
│   │   └── path_guard.py
│   ├── banking/
│   │   ├── __init__.py
│   │   ├── connector.py
│   │   └── statement_parser.py
│   ├── ledger/
│   │   ├── __init__.py
│   │   ├── db.py
│   │   ├── coa.py
│   │   └── journal_manager.py
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── categorizer.py
│   │   └── anomaly_detector.py
│   ├── reconciliation/
│   │   ├── __init__.py
│   │   └── reconciler.py
│   ├── reports/
│   │   ├── __init__.py
│   │   └── financial_statements.py
│   └── main.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_models.py
│   ├── test_guardrails.py
│   ├── test_ledger.py
│   ├── test_banking.py
│   ├── test_categorizer.py
│   ├── test_reconciliation.py
│   ├── test_reports.py
│   └── test_cli.py
├── requirements.txt
└── run.yaml
```

---

## 2. Phase-by-Phase Roadmap

### Phase 1: Models & Configuration
- Create `requirements.txt` with dependencies (`pydantic`, `typer`, `rich`, `pyyaml`, `pytest`, `pytest-cov`).
- Implement `src/config.py` with account types, default COA mappings, and path constants.
- Implement Pydantic data models for `Account`, `BankTransaction`, `JournalLeg`, `JournalEntry`, `ReconciliationResult`, `FinancialReport`.

### Phase 2: Accounting & Security Guardrails
- Implement `BalanceGuard`: Enforces $\sum \text{Debits} == \sum \text{Credits}$ and minimum 2 legs.
- Implement `DedupGuard`: Computes SHA-256 fingerprint for idempotent bank ingestion.
- Implement `PolicyGuard`: Checks for spending spikes, off-hours charges, and unapproved expenses.
- Implement `PathGuard`: Prevents directory traversal attacks.

### Phase 3 & 4: General Ledger, COA & Banking Ingestion
- Implement `Database`: SQLite schema with transactions, journal entries, legs, and accounts.
- Implement `ChartOfAccounts`: Initializes standard 5-category corporate COA.
- Implement `JournalManager`: Validates and posts balanced journal entries to the database.
- Implement `StatementParser` & `BankingConnector`: Parses CSV and JSON mock Plaid feeds.

### Phase 5 & 6: Categorization, Reconciliation & Financial Reports
- Implement `ExpenseCategorizer`: Autonomous rule/pattern engine mapping transactions to COA.
- Implement `AnomalyDetector`: Identifies duplicates, unusual amounts, and weekend charges.
- Implement `BankReconciler`: Matches bank feeds against GL legs and produces variance reports.
- Implement `FinancialStatementGenerator`: Computes Income Statement, Balance Sheet, Trial Balance, and Tax Summary.

### Phase 7 & 8: CLI, Pytest Suite & Submission Readiness
- Implement Typer CLI (`init`, `sync`, `categorize`, `post`, `reconcile`, `report`, `anomalies`, `demo`).
- Populate realistic sample bank statements under `data/sample_statements/`.
- Author comprehensive test suite achieving $\ge 80\%$ test coverage.
- Author `run.yaml` and `docs/README.md`.
