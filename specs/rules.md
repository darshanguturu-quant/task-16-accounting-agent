# Engineering Rules & Guardrails Specification
## Task 16: Autonomous Accounting Agent & Banking Expense Engine

---

## 1. Core Engineering Principles
1. **Double-Entry Invariant Principle**:
   - No transaction or journal entry may be committed to the database unless the sum of debits exactly matches the sum of credits ($\sum \text{Debits} - \sum \text{Credits} = 0.00$).
   - Rounding differences must not exceed \$0.001.
2. **Idempotent Ingestion Principle**:
   - Re-running a bank sync or ingesting an identical CSV/OFX statement must never duplicate entries or alter account balances.
3. **Immutability of Historical Journal Entries**:
   - Once a journal entry is marked `POSTED`, it cannot be directly deleted or updated.
   - Corrections must be made via an explicit reversing journal entry (`REVERSAL`) with an audit memo reference.
4. **Offline Autonomy**:
   - The entire accounting system must run locally using embedded SQLite storage without requiring cloud database setup or external SaaS credentials.

---

## 2. Guardrails Architecture

### Guardrail 1: Double-Entry Invariant Guard (`src/guardrails/balance_guard.py`)
- Verifies that every journal entry proposal has at least two legs (one debit and one credit).
- Validates that $\sum \text{Debits} == \sum \text{Credits}$.
- Rejects unbalanced entries with `UnbalancedJournalEntryError`.

### Guardrail 2: Banking Deduplication Guard (`src/guardrails/dedup_guard.py`)
- Generates a deterministic SHA-256 fingerprint from transaction fields.
- Checks database uniqueness index before inserting raw bank transactions.

### Guardrail 3: Anomaly & Policy Guard (`src/guardrails/policy_guard.py`)
- Enforces corporate expense limits (e.g. single unapproved expense $> \$5,000$ requires Controller review).
- Detects velocity spikes ($>3\sigma$ above historical vendor average).

### Guardrail 4: Filesystem Path Guard (`src/guardrails/path_guard.py`)
- Ensures statement ingestion and report exports remain strictly inside the authorized sandbox root.

---

## 3. Error Handling & Invariant Exceptions
- `UnbalancedJournalEntryError`: Sum of debits does not equal sum of credits.
- `DuplicateTransactionError`: Transaction has already been ingested.
- `InvalidAccountCodeError`: Specified account code does not exist in Chart of Accounts.
- `ReconciliationMismatchError`: Bank statement ending balance does not match reconciled book balance.
