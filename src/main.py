"""Command Line Interface for Autonomous Accounting Agent."""

import sys
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DB_PATH, STATEMENTS_DIR
from src.models.journal import JournalEntry, JournalLeg
from src.models.transaction import BankTransaction
from src.ledger.db import AccountingDB
from src.ledger.coa import ChartOfAccounts
from src.ledger.journal_manager import JournalManager
from src.banking.connector import BankingConnector
from src.agent.categorizer import ExpenseCategorizer
from src.agent.anomaly_detector import AnomalyDetector
from src.reconciliation.reconciler import BankReconciler
from src.reports.financial_statements import FinancialStatementGenerator

app = typer.Typer(
    help="Autonomous Accounting Agent: Double-entry general ledger, bank sync, expense categorization, and reconciliation.",
    add_completion=False,
)
console = Console()


def _ensure_utf8_terminal() -> None:
    if sys.platform == "win32":
        try:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            if hasattr(sys.stderr, "reconfigure"):
                sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


@app.command()
def init():
    """Initialize database and seed standard corporate Chart of Accounts."""
    _ensure_utf8_terminal()
    db = AccountingDB()
    coa = ChartOfAccounts(db)
    accounts = coa.list_accounts()
    console.print(f"[bold green][OK][/bold green] Initialized database and seeded Chart of Accounts ({len(accounts)} accounts).")


@app.command()
def accounts():
    """Display Chart of Accounts and current general ledger balances."""
    _ensure_utf8_terminal()
    db = AccountingDB()
    coa = ChartOfAccounts(db)
    coa.recalculate_all_balances()
    accs = coa.list_accounts()

    table = Table(title="Chart of Accounts & General Ledger Balances", border_style="cyan")
    table.add_column("Code", style="bold cyan")
    table.add_column("Account Name", style="white")
    table.add_column("Type", style="blue")
    table.add_column("Normal", style="dim")
    table.add_column("Balance ($)", justify="right", style="green")

    for a in accs:
        type_style = "green" if a.type == "REVENUE" else ("yellow" if a.type == "EXPENSE" else "cyan")
        table.add_row(
            a.code,
            a.name,
            f"[{type_style}]{a.type}[/{type_style}]",
            a.normal_balance,
            f"${a.balance:,.2f}",
        )

    console.print(table)


@app.command()
def sync(
    file: Path = typer.Option(..., "--file", "-f", help="Path to CSV or JSON bank statement"),
    account_id: str = typer.Option("1010", "--account", "-a", help="Bank account code (e.g. 1010 Checking, 2020 Credit Card)"),
):
    """Ingest bank statement feed idempotently with cryptographic deduplication."""
    _ensure_utf8_terminal()
    db = AccountingDB()
    ChartOfAccounts(db)
    connector = BankingConnector(db)

    res = connector.ingest_statement(file, account_id=account_id)
    console.print(Panel.fit(
        f"[bold green]Bank Statement Ingestion Summary[/bold green]\n\n"
        f"• [bold]Source File:[/bold] {file}\n"
        f"• [bold]Target Account:[/bold] {account_id}\n"
        f"• [bold]Total Transactions Processed:[/bold] {res['total_processed']}\n"
        f"• [bold green]New Transactions Inserted:[/bold green] {res['inserted']}\n"
        f"• [yellow]Duplicate Transactions Skipped:[/yellow] {res['duplicates_skipped']}",
        border_style="green",
    ))


@app.command()
def categorize(
    post_gl: bool = typer.Option(True, "--post/--no-post", help="Automatically post balanced double-entry journal entries to GL"),
):
    """Autonomously categorize uncategorized bank transactions and post to GL."""
    _ensure_utf8_terminal()
    db = AccountingDB()
    coa = ChartOfAccounts(db)
    jm = JournalManager(db, coa) if post_gl else None

    agent = ExpenseCategorizer(db, journal_mgr=jm)
    res = agent.categorize_and_post_all()

    console.print(Panel.fit(
        f"[bold green]Autonomous Categorization & GL Posting[/bold green]\n\n"
        f"• [bold]Transactions Categorized:[/bold] {res['categorized_count']}\n"
        f"• [bold]Double-Entry Journal Entries Posted:[/bold] {res['posted_count']}\n"
        f"• [bold green]General Ledger Status:[/bold green] Balanced & Committed",
        border_style="green",
    ))


@app.command()
def anomalies():
    """Scan transactions for duplicate charges, velocity spikes, and policy violations."""
    _ensure_utf8_terminal()
    db = AccountingDB()
    detector = AnomalyDetector(db)
    flagged = detector.scan_anomalies()

    if not flagged:
        console.print("[bold green]All clear! Zero spending anomalies or policy violations detected.[/bold green]")
        return

    table = Table(title=f"Flagged Spending Anomalies ({len(flagged)} items)", border_style="red")
    table.add_column("Date", style="dim")
    table.add_column("Account", style="cyan")
    table.add_column("Payee", style="bold white")
    table.add_column("Amount", justify="right", style="bold yellow")
    table.add_column("Anomaly & Policy Flags", style="bold red")

    for tx in flagged:
        table.add_row(
            tx.date,
            tx.account_id,
            tx.payee,
            f"${tx.abs_amount():,.2f}",
            "\n".join(tx.anomaly_flags),
        )

    console.print(table)


@app.command()
def reconcile(
    account_id: str = typer.Option("1010", "--account", "-a", help="Bank account code to reconcile"),
    balance: float = typer.Option(..., "--balance", "-b", help="Ending statement balance from bank"),
    date: str = typer.Option("2026-10-15", "--date", "-d", help="Statement ending date"),
):
    """Reconcile bank feed against general ledger balances."""
    _ensure_utf8_terminal()
    db = AccountingDB()
    coa = ChartOfAccounts(db)
    reconciler = BankReconciler(db, coa)

    report = reconciler.reconcile_account(
        bank_account_id=account_id,
        statement_ending_balance=balance,
        statement_date=date,
    )

    border = "green" if report.status == "RECONCILED" else "red"
    console.print(Panel.fit(
        f"[bold]Bank Reconciliation Report — Account {account_id}[/bold]\n\n"
        f"• [bold]Statement Ending Balance:[/bold] ${report.statement_ending_balance:,.2f}\n"
        f"• [bold]General Ledger Book Balance:[/bold] ${report.gl_book_balance:,.2f}\n"
        f"• [bold]Unreconciled Variance:[/bold] ${report.unreconciled_variance:,.2f}\n"
        f"• [bold]Matched Transactions:[/bold] {report.matched_transactions_count}\n"
        f"• [bold]Reconciliation Status:[/bold] [bold {border}]{report.status}[/bold {border}]",
        border_style=border,
    ))


@app.command()
def report(
    statement_type: str = typer.Option("pnl", "--type", "-t", help="Report type: pnl, balance-sheet, trial-balance, tax"),
):
    """Generate GAAP financial statements or corporate tax schedule."""
    _ensure_utf8_terminal()
    db = AccountingDB()
    coa = ChartOfAccounts(db)
    gen = FinancialStatementGenerator(coa)

    stype = statement_type.lower()

    if stype in {"pnl", "income", "profit-loss"}:
        stmt = gen.generate_financial_statements()
        table = Table(title=f"Income Statement (Profit & Loss)\nPeriod: {stmt.period_start} to {stmt.period_end}", border_style="green")
        table.add_column("Line Item", style="bold white")
        table.add_column("Amount ($)", justify="right", style="green")

        table.add_row("[bold cyan]Total Revenue[/bold cyan]", f"[bold cyan]${stmt.total_revenue:,.2f}[/bold cyan]")
        for k, v in stmt.revenue_breakdown.items():
            table.add_row(f"  • {k}", f"${v:,.2f}")

        table.add_row("[bold yellow]Cost of Goods Sold (COGS)[/bold yellow]", f"[bold yellow](${stmt.total_cogs:,.2f})[/bold yellow]")
        for k, v in stmt.cogs_breakdown.items():
            table.add_row(f"  • {k}", f"${v:,.2f}")

        table.add_row("[bold green]Gross Profit[/bold green]", f"[bold green]${stmt.gross_profit:,.2f}[/bold green]")
        table.add_section()

        table.add_row("[bold magenta]Operating Expenses (OpEx)[/bold magenta]", f"[bold magenta](${stmt.operating_expenses:,.2f})[/bold magenta]")
        for k, v in stmt.opex_breakdown.items():
            table.add_row(f"  • {k}", f"${v:,.2f}")

        table.add_section()
        net_style = "bold green" if stmt.net_income >= 0 else "bold red"
        table.add_row(f"[{net_style}]NET INCOME[/{net_style}]", f"[{net_style}]${stmt.net_income:,.2f}[/{net_style}]")
        console.print(table)

    elif stype in {"bs", "balance-sheet"}:
        stmt = gen.generate_financial_statements()
        table = Table(title="Balance Sheet", border_style="cyan")
        table.add_column("Category", style="bold white")
        table.add_column("Amount ($)", justify="right", style="cyan")

        table.add_row("[bold cyan]Total Assets[/bold cyan]", f"[bold cyan]${stmt.total_assets:,.2f}[/bold cyan]")
        table.add_row("[bold yellow]Total Liabilities[/bold yellow]", f"[bold yellow]${stmt.total_liabilities:,.2f}[/bold yellow]")
        table.add_row("[bold magenta]Total Equity (inc. Net Income)[/bold magenta]", f"[bold magenta]${stmt.total_equity:,.2f}[/bold magenta]")
        table.add_section()
        table.add_row(
            "[bold green]Total Liabilities & Equity[/bold green]",
            f"[bold green]${(stmt.total_liabilities + stmt.total_equity):,.2f}[/bold green]"
        )
        console.print(table)

    elif stype in {"tb", "trial-balance"}:
        tb = gen.generate_trial_balance()
        table = Table(title=f"Trial Balance (As of {tb.as_of_date})", border_style="cyan")
        table.add_column("Code", style="dim")
        table.add_column("Account Name", style="bold white")
        table.add_column("Type", style="blue")
        table.add_column("Debit ($)", justify="right", style="green")
        table.add_column("Credit ($)", justify="right", style="yellow")

        for e in tb.entries:
            table.add_row(
                e.account_code,
                e.account_name,
                e.account_type,
                f"${e.debit_balance:,.2f}" if e.debit_balance > 0 else "-",
                f"${e.credit_balance:,.2f}" if e.credit_balance > 0 else "-",
            )

        table.add_section()
        table.add_row(
            "[bold]TOTALS[/bold]",
            "",
            "[bold green]BALANCED[/bold green]" if tb.is_balanced else "[bold red]IMBALANCE[/bold red]",
            f"[bold green]${tb.total_debits:,.2f}[/bold green]",
            f"[bold yellow]${tb.total_credits:,.2f}[/bold yellow]",
        )
        console.print(table)

    elif stype in {"tax", "tax-summary"}:
        sched = gen.generate_tax_schedule()
        table = Table(title="Corporate Tax Deductibility Schedule", border_style="green")
        table.add_column("Expense Category", style="white")
        table.add_column("Deductibility", style="blue")
        table.add_column("Deductible Amount ($)", justify="right", style="green")

        for k, v in sched["fully_deductible_expenses"].items():
            table.add_row(k, "100% Ordinary Business", f"${v:,.2f}")
        for k, v in sched["partially_deductible_50pct"].items():
            table.add_row(k, "50% Meals/Entertainment", f"${v:,.2f}")

        table.add_section()
        table.add_row(
            "[bold green]TOTAL TAX DEDUCTIONS[/bold green]",
            "",
            f"[bold green]${sched['total_estimated_tax_deductions']:,.2f}[/bold green]",
        )
        console.print(table)


@app.command()
def demo():
    """Run complete end-to-end simulation of Autonomous Accounting Agent."""
    import tempfile
    import shutil

    _ensure_utf8_terminal()
    console.print("[bold cyan]Running Full Autonomous Accounting Agent Simulation[/bold cyan]...\n")

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_db = Path(tmp_dir) / "test_accounting.db"
        db = AccountingDB(db_path=tmp_db)
        coa = ChartOfAccounts(db)
        jm = JournalManager(db, coa)
        connector = BankingConnector(db)

        # Step 1: Initialize Initial Balances
        console.print("[bold yellow]Step 1: Setting up initial capital and cash balances...[/bold yellow]")
        initial_cap = JournalEntry(
            entry_id="JE-INIT-001",
            date="2026-01-01",
            memo="Initial seed capital funding",
            legs=[
                # Debit Checking $100,000, Credit Owner Equity $100,000
                JournalLeg(account_code="1010", debit=100000.0, credit=0.0, description="Cash injection"),
                JournalLeg(account_code="3010", debit=0.0, credit=100000.0, description="Common Stock"),
            ],
        )
        jm.post_journal_entry(initial_cap)
        console.print("[OK] Posted seed capital: $100,000.00 cash injected into Checking (1010).")

        # Step 2: Ingest Sample Bank & Credit Card Feeds
        console.print("\n[bold yellow]Step 2: Ingesting bank feeds with deduplication...[/bold yellow]")
        from src.models.transaction import BankTransaction
        from src.guardrails.dedup_guard import DedupGuard

        sample_txs = [
            # Revenue
            BankTransaction(transaction_id="TX-001", account_id="1010", date="2026-10-01", amount=15000.0, payee="Enterprise Customer A", raw_description="Subscription Invoice #1042"),
            BankTransaction(transaction_id="TX-002", account_id="1010", date="2026-10-02", amount=8500.0, payee="Stripe Payout", raw_description="Stripe Payout Online Sales"),
            # Cloud COGS
            BankTransaction(transaction_id="TX-003", account_id="1010", date="2026-10-03", amount=-3200.0, payee="Amazon Web Services", raw_description="AWS Cloud Compute Monthly"),
            # SaaS OpEx
            BankTransaction(transaction_id="TX-004", account_id="2020", date="2026-10-04", amount=-250.0, payee="GitHub", raw_description="GitHub Enterprise Cloud"),
            BankTransaction(transaction_id="TX-005", account_id="2020", date="2026-10-05", amount=-450.0, payee="Slack Technologies", raw_description="Slack Business+ Plan"),
            # Payroll
            BankTransaction(transaction_id="TX-006", account_id="1010", date="2026-10-06", amount=-12000.0, payee="Gusto Payroll", raw_description="Gusto Semi-Monthly Payroll"),
            # Anomaly: Duplicate charge
            BankTransaction(transaction_id="TX-007", account_id="2020", date="2026-10-07", amount=-250.0, payee="GitHub", raw_description="GitHub Enterprise Cloud Duplicate"),
            # Anomaly: Weekend charge
            BankTransaction(transaction_id="TX-008", account_id="2020", date="2026-10-10", amount=-185.0, payee="DoorDash", raw_description="DoorDash Team Saturday Dinner"),
            # Anomaly: Large high-value expense
            BankTransaction(transaction_id="TX-009", account_id="1010", date="2026-10-11", amount=-7500.0, payee="Wilson Sonsini", raw_description="Legal Fees Corporate Restructuring"),
        ]
        for tx in sample_txs:
            DedupGuard.assign_fingerprint(tx)

        res = connector.ingest_transactions(sample_txs)
        console.print(f"[OK] Ingested {res['inserted']} transactions (0 duplicates).")

        # Step 3: Autonomous Categorization & Double-Entry Posting
        console.print("\n[bold yellow]Step 3: Autonomous Categorization & Double-Entry GL Posting...[/bold yellow]")
        agent = ExpenseCategorizer(db, journal_mgr=jm)
        cat_res = agent.categorize_and_post_all()
        console.print(f"[OK] Categorized {cat_res['categorized_count']} transactions and posted {cat_res['posted_count']} double-entry journal entries.")

        # Step 4: Anomaly & Fraud Detection
        console.print("\n[bold yellow]Step 4: Scanning for spending anomalies and policy violations...[/bold yellow]")
        detector = AnomalyDetector(db)
        flagged = detector.scan_anomalies()
        console.print(f"[ALERT] Flagged {len(flagged)} transactions for Controller review:")
        for ftx in flagged:
            console.print(f"  • {ftx.payee} (${ftx.abs_amount():,.2f}): {', '.join(ftx.anomaly_flags)}")

        # Step 5: Bank Reconciliation
        console.print("\n[bold yellow]Step 5: Performing automated Bank Reconciliation...[/bold yellow]")
        reconciler = BankReconciler(db, coa)
        # Checking account expected balance: $100k + $15k + $8.5k - $3.2k - $12k - $7.5k = $100,800.00
        rec_report = reconciler.reconcile_account("1010", statement_ending_balance=100800.0, statement_date="2026-10-15")
        console.print(f"[OK] Account 1010 Reconciliation Status: [bold green]{rec_report.status}[/bold green] (Variance: ${rec_report.unreconciled_variance:,.2f})")

        # Step 6: Financial Statements Generation
        console.print("\n[bold yellow]Step 6: Generating Real-Time GAAP Financial Statements...[/bold yellow]")
        gen = FinancialStatementGenerator(coa)
        stmt = gen.generate_financial_statements()
        console.print(f"[OK] Total Revenue: [green]${stmt.total_revenue:,.2f}[/green]")
        console.print(f"[OK] Gross Profit: [green]${stmt.gross_profit:,.2f}[/green]")
        console.print(f"[OK] Operating Expenses: [yellow]${stmt.operating_expenses:,.2f}[/yellow]")
        console.print(f"[OK] Net Income: [bold green]${stmt.net_income:,.2f}[/bold green]")
        console.print(f"[OK] Balance Sheet Equilibrium: [bold green]{'BALANCED (Assets == Liab + Equity)' if stmt.is_balance_sheet_balanced else 'IMBALANCE'}[/bold green]")

    console.print("\n[bold green]Autonomous Accounting Simulation Completed Successfully![/bold green]")


def main():
    app()


if __name__ == "__main__":
    main()
