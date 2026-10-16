# System Architecture Specification
## Task 16: Autonomous Accounting Agent & Banking Expense Engine

---

## 1. High-Level Architecture

The Accounting Agent is organized into four distinct architectural layers: Banking Ingestion Layer, Agentic Reasoning & Classification Layer, Double-Entry General Ledger Layer, and Financial Reporting & Reconciliation Layer.

```mermaid
flowchart TD
    subgraph Ingestion["1. Banking Ingestion Layer"]
        BankAPI[Plaid/Open Banking Mock Feed] --> IngestionEngine[Banking Feed Ingestor]
        Statements[CSV / OFX Bank Statements] --> IngestionEngine
        IngestionEngine --> Deduplicator{SHA-256 Deduplication Guard}
        Deduplicator -->|Unique| StagedFeeds[(Raw Bank Transactions)]
    end

    subgraph Reasoning["2. Agentic Reasoning & Categorization"]
        StagedFeeds --> Categorizer[Expense Categorization Agent]
        COA[(Chart of Accounts)] --> Categorizer
        Categorizer --> AnomalyDetector[Anomaly & Policy Detector]
        AnomalyDetector --> CategorizedTx[(Categorized Transactions & Risk Flags)]
    end

    subgraph Ledger["3. Double-Entry General Ledger"]
        CategorizedTx --> InvariantGate{Double-Entry Invariant Guard}
        InvariantGate -->|Debits == Credits| JournalEngine[Journal Entry Processor]
        JournalEngine --> SQLiteDB[(SQLite General Ledger & Legs)]
    end

    subgraph Reconciliation["4. Reconciliation & Reporting Layer"]
        SQLiteDB & StagedFeeds --> Reconciler[Bank Reconciliation Engine]
        Reconciler --> AuditLog[(Reconciliation Audit)]
        SQLiteDB --> ReportGenerator[Financial Statement Generator]
        ReportGenerator --> Reports[P&L, Balance Sheet, Trial Balance, Tax Summary]
    end
```

---

## 2. Core Subsystems

### 2.1 Banking Ingestion Engine (`src/banking/`)
- Ingests banking transactions across multiple account types (Checking, Credit Card, Merchant).
- Computes SHA-256 fingerprint for every incoming transaction:
  $$\text{Fingerprint} = \text{SHA256}(\text{account\_id} + \text{date} + \text{amount} + \text{description})$$
- Filters out duplicate records idempotently before staging.

### 2.2 Expense Categorization & Anomaly Agent (`src/agent/`)
- Maps vendor strings to standardized Chart of Accounts codes using pattern heuristics:
  - AWS, GCP, Azure $\rightarrow$ `5010 (Cloud & Hosting Infrastructure)`
  - GitHub, Slack, Notion, OpenAI $\rightarrow$ `6010 (Software Subscriptions & SaaS)`
  - Gusto, Rippling, ADP $\rightarrow$ `6020 (Salaries & Employee Wages)`
  - Delta, Uber, Marriott $\rightarrow$ `6030 (Travel, Meals & Entertainment)`
  - WeWork, Regus $\rightarrow$ `6040 (Rent & Facilities)`
  - Cooley, Wilson Sonsini $\rightarrow$ `6050 (Legal & Professional Services)`
- Flags anomalies:
  - Duplicate transaction within 7-day window
  - Velocity spike ($>3\sigma$ above vendor average)
  - Prohibited categories or non-business expenditures

### 2.3 Double-Entry General Ledger Engine (`src/ledger/`)
- Enforces strict mathematical equilibrium:
  $$\sum \text{Debits} \equiv \sum \text{Credits}$$
- Posts paired journal entries:
  - Example: Expense of \$500 for AWS on Corporate Card:
    - Debit `5010: Cloud Hosting`: \$500.00
    - Credit `2010: Corporate Credit Card`: \$500.00
- Tracks historical balances for every account code in SQLite.

### 2.4 Bank Reconciliation & Reporting Engine (`src/reconciliation/` & `src/reports/`)
- Matches bank transaction records against general ledger legs.
- Identifies in-transit deposits, outstanding checks, or unposted bank fees.
- Generates GAAP-compliant financial statements:
  - Income Statement (Profit & Loss)
  - Balance Sheet (Assets = Liabilities + Equity)
  - Trial Balance
  - Corporate Tax Deductibility Schedule
