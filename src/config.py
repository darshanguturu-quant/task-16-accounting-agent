"""Configuration and Chart of Accounts constants for Autonomous Accounting Agent."""

from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "accounting.db"
STATEMENTS_DIR = DATA_DIR / "sample_statements"
EXPORTS_DIR = DATA_DIR / "exports"

# Account Types
TYPE_ASSET = "ASSET"
TYPE_LIABILITY = "LIABILITY"
TYPE_EQUITY = "EQUITY"
TYPE_REVENUE = "REVENUE"
TYPE_EXPENSE = "EXPENSE"

VALID_ACCOUNT_TYPES = [
    TYPE_ASSET,
    TYPE_LIABILITY,
    TYPE_EQUITY,
    TYPE_REVENUE,
    TYPE_EXPENSE,
]

# Normal Balance Mapping (which leg increases the account)
NORMAL_BALANCES = {
    TYPE_ASSET: "DEBIT",
    TYPE_EXPENSE: "DEBIT",
    TYPE_LIABILITY: "CREDIT",
    TYPE_EQUITY: "CREDIT",
    TYPE_REVENUE: "CREDIT",
}

# Standard Default Chart of Accounts
DEFAULT_COA = [
    {"code": "1010", "name": "Corporate Checking", "type": TYPE_ASSET, "description": "Primary operating bank checking account"},
    {"code": "1020", "name": "Savings & Treasury", "type": TYPE_ASSET, "description": "High yield operational reserve account"},
    {"code": "1100", "name": "Accounts Receivable", "type": TYPE_ASSET, "description": "Amounts owed by customers"},
    {"code": "1500", "name": "Computer & Office Equipment", "type": TYPE_ASSET, "description": "Capitalized physical IT hardware"},
    {"code": "2010", "name": "Accounts Payable", "type": TYPE_LIABILITY, "description": "Amounts owed to suppliers and vendors"},
    {"code": "2020", "name": "Corporate Credit Card", "type": TYPE_LIABILITY, "description": "Revolving corporate charge card (Brex/Amex)"},
    {"code": "2030", "name": "Accrued Payroll", "type": TYPE_LIABILITY, "description": "Earned but unpaid wages"},
    {"code": "3010", "name": "Owner's Equity / Common Stock", "type": TYPE_EQUITY, "description": "Paid-in capital from shareholders"},
    {"code": "3020", "name": "Retained Earnings", "type": TYPE_EQUITY, "description": "Cumulative historical net earnings"},
    {"code": "4010", "name": "SaaS Subscription Revenue", "type": TYPE_REVENUE, "description": "Recurring customer software licenses"},
    {"code": "4020", "name": "Professional Services Revenue", "type": TYPE_REVENUE, "description": "Consulting and implementation fees"},
    {"code": "5010", "name": "Cloud Infrastructure & Hosting", "type": TYPE_EXPENSE, "description": "AWS, GCP, Azure, compute costs (COGS)"},
    {"code": "5020", "name": "Payment Processing Fees", "type": TYPE_EXPENSE, "description": "Stripe, merchant gateway merchant fees (COGS)"},
    {"code": "6010", "name": "Software Subscriptions & SaaS", "type": TYPE_EXPENSE, "description": "GitHub, Slack, Notion, OpenAI, internal tools (OpEx)"},
    {"code": "6020", "name": "Salaries & Wages", "type": TYPE_EXPENSE, "description": "Direct payroll and contractor compensation (OpEx)"},
    {"code": "6030", "name": "Travel, Meals & Entertainment", "type": TYPE_EXPENSE, "description": "Airlines, hotels, rideshare, client dinners (OpEx)"},
    {"code": "6040", "name": "Rent & Facilities", "type": TYPE_EXPENSE, "description": "Office space lease and utilities (OpEx)"},
    {"code": "6050", "name": "Legal & Professional Services", "type": TYPE_EXPENSE, "description": "Corporate counsel, accounting, audit fees (OpEx)"},
    {"code": "6060", "name": "Marketing & Advertising", "type": TYPE_EXPENSE, "description": "Online ads, sponsorship, conference booths (OpEx)"},
    {"code": "6070", "name": "Office Supplies & General", "type": TYPE_EXPENSE, "description": "General supplies, postage, bank charges (OpEx)"},
]

# Policy Thresholds
MAX_UNAPPROVED_EXPENSE = 5000.0
ANOMALY_ZSCORE_THRESHOLD = 3.0
DUPLICATE_WINDOW_DAYS = 7
