"""Autonomous expense categorization engine mapping bank transactions to Chart of Accounts."""

import re
from typing import Dict, List, Optional
from src.models.transaction import BankTransaction
from src.models.journal import JournalEntry, JournalLeg
from src.ledger.db import AccountingDB
from src.ledger.journal_manager import JournalManager


class ExpenseCategorizer:
    """Classifies merchant descriptions into Chart of Accounts categories and synthesizes balanced journal entries."""

    RULES: List[tuple] = [
        # Revenue Inflows
        ("4010", [r"subscription", r"stripe\s+payout", r"customer\s+payment", r"wire\s+inflow", r"saas\s+sales"]),
        ("4020", [r"consulting", r"professional\s+services", r"retainer", r"advisory"]),

        # COGS
        ("5010", [r"aws", r"amazon\s+web\s+services", r"gcp", r"google\s+cloud", r"azure", r"digitalocean", r"datadog", r"cloudflare"]),
        ("5020", [r"stripe\s+processing", r"merchant\s+fee", r"paypal\s+fee", r"interchange"]),

        # OpEx
        ("6010", [r"github", r"gitlab", r"slack", r"notion", r"openai", r"anthropic", r"zoom", r"jira", r"atlassian", r"figma", r"1password", r"google\s+workspace"]),
        ("6020", [r"gusto", r"rippling", r"adp", r"payroll", r"trinet", r"wages", r"contractor\s+pay"]),
        ("6030", [r"delta", r"united\s+air", r"american\s+air", r"uber", r"lyft", r"airbnb", r"marriott", r"hilton", r"doordash", r"grubhub", r"restaurant"]),
        ("6040", [r"wework", r"regus", r"office\s+rent", r"lease", r"coned", r"pg&e", r"electric", r"utilities"]),
        ("6050", [r"cooley", r"wilson\s+sonsini", r"latham", r"pwc", r"kpmg", r"ernst", r"cpa", r"legal\s+fees", r"attorney"]),
        ("6060", [r"google\s+ads", r"meta\s+ads", r"facebook\s+ads", r"linkedin\s+ads", r"sponsorship", r"conference\s+booth", r"marketing"]),
        ("6070", [r"staples", r"office\s+depot", r"usps", r"fedex", r"ups", r"bank\s+fee", r"wire\s+fee", r"service\s+charge"]),
    ]

    def __init__(self, db: AccountingDB, journal_mgr: Optional[JournalManager] = None):
        self.db = db
        self.journal_mgr = journal_mgr

    def classify(self, text: str, is_inflow: bool = False) -> str:
        """Classify transaction description into target account code."""
        lower = text.lower()
        if is_inflow:
            for code, patterns in self.RULES[:2]:
                for pat in patterns:
                    if re.search(pat, lower):
                        return code
            return "4010"  # Default revenue

        # Expense search
        for code, patterns in self.RULES[2:]:
            for pat in patterns:
                if re.search(pat, lower):
                    return code

        # Default general opex
        return "6070"

    def categorize_transaction(self, tx: BankTransaction) -> str:
        """Categorize a bank transaction and assign category_code."""
        is_inflow = tx.amount > 0.0
        combined = f"{tx.payee} {tx.raw_description}"
        code = self.classify(combined, is_inflow=is_inflow)
        tx.category_code = code
        self.db.update_transaction_category(tx.transaction_id, code)
        return code

    def create_journal_entry(self, tx: BankTransaction) -> JournalEntry:
        """Create a balanced double-entry JournalEntry for a categorized BankTransaction."""
        category_code = tx.category_code or self.categorize_transaction(tx)
        entry_id = f"JE-{tx.transaction_id}"
        memo = f"Bank Sync: {tx.payee} - {tx.raw_description}"
        abs_amt = tx.abs_amount()

        if tx.is_expense():
            # Expense: Debit the Expense Category, Credit the Bank Account (Cash outflow)
            legs = [
                JournalLeg(account_code=category_code, debit=abs_amt, credit=0.0, description=f"Expense: {tx.payee}"),
                JournalLeg(account_code=tx.account_id, debit=0.0, credit=abs_amt, description=f"Payment from {tx.account_id}"),
            ]
        else:
            # Revenue/Inflow: Debit the Bank Account (Cash inflow), Credit Revenue Category
            legs = [
                JournalLeg(account_code=tx.account_id, debit=abs_amt, credit=0.0, description=f"Deposit into {tx.account_id}"),
                JournalLeg(account_code=category_code, debit=0.0, credit=abs_amt, description=f"Revenue: {tx.payee}"),
            ]

        entry = JournalEntry(
            entry_id=entry_id,
            date=tx.date,
            memo=memo,
            reference=tx.transaction_id,
            status="POSTED",
            legs=legs,
        )
        return entry

    def categorize_and_post_all(self) -> Dict[str, int]:
        """Categorize all uncategorized bank transactions and post journal entries."""
        txs = self.db.list_bank_transactions()
        categorized_count = 0
        posted_count = 0

        for tx in txs:
            if not tx.category_code:
                self.categorize_transaction(tx)
                categorized_count += 1

            if self.journal_mgr:
                je = self.create_journal_entry(tx)
                self.journal_mgr.post_journal_entry(je)
                posted_count += 1

        return {
            "categorized_count": categorized_count,
            "posted_count": posted_count,
        }
