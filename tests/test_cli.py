"""CLI integration tests for accounting agent."""

from typer.testing import CliRunner
from src.main import app
from src.config import STATEMENTS_DIR

runner = CliRunner()


def test_cli_help():
    res = runner.invoke(app, ["--help"])
    assert res.exit_code == 0
    assert "Autonomous Accounting Agent" in res.stdout
    assert "sync" in res.stdout
    assert "reconcile" in res.stdout
    assert "report" in res.stdout


def test_cli_init():
    res = runner.invoke(app, ["init"])
    assert res.exit_code == 0
    assert "Initialized database" in res.stdout


def test_cli_accounts():
    res = runner.invoke(app, ["accounts"])
    assert res.exit_code == 0
    assert "Chart of Accounts" in res.stdout


def test_cli_sync_and_categorize():
    csv_file = STATEMENTS_DIR / "checking_statement.csv"
    res1 = runner.invoke(app, ["sync", "--file", str(csv_file), "--account", "1010"])
    assert res1.exit_code == 0
    assert "Bank Statement Ingestion Summary" in res1.stdout

    res2 = runner.invoke(app, ["categorize"])
    assert res2.exit_code == 0
    assert "Autonomous Categorization" in res2.stdout


def test_cli_report_pnl_and_balance_sheet():
    res1 = runner.invoke(app, ["report", "--type", "pnl"])
    assert res1.exit_code == 0
    assert "Income Statement" in res1.stdout

    res2 = runner.invoke(app, ["report", "--type", "balance-sheet"])
    assert res2.exit_code == 0
    assert "Balance Sheet" in res2.stdout

    res3 = runner.invoke(app, ["report", "--type", "trial-balance"])
    assert res3.exit_code == 0
    assert "Trial Balance" in res3.stdout
