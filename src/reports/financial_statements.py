"""Financial statement generator for P&L, Balance Sheet, Trial Balance, and Tax Schedule."""

from typing import Dict, List, Tuple
from src.config import (
    TYPE_ASSET, TYPE_LIABILITY, TYPE_EQUITY, TYPE_REVENUE, TYPE_EXPENSE
)
from src.models.report import (
    FinancialStatementReport, TrialBalanceEntry, TrialBalanceReport
)
from src.ledger.coa import ChartOfAccounts


class FinancialStatementGenerator:
    """Generates standard GAAP-compliant financial statements and tax deductions reports."""

    def __init__(self, coa: ChartOfAccounts):
        self.coa = coa

    def generate_trial_balance(self, as_of_date: str = "2026-10-15") -> TrialBalanceReport:
        """Generate Trial Balance verifying that total debits equal total credits."""
        self.coa.recalculate_all_balances()
        accounts = self.coa.list_accounts()

        entries: List[TrialBalanceEntry] = []
        tot_deb = 0.0
        tot_cred = 0.0

        for acc in accounts:
            if abs(acc.balance) < 0.001:
                continue

            if acc.normal_balance == "DEBIT":
                deb = acc.balance if acc.balance > 0 else 0.0
                cred = abs(acc.balance) if acc.balance < 0 else 0.0
            else:
                cred = acc.balance if acc.balance > 0 else 0.0
                deb = abs(acc.balance) if acc.balance < 0 else 0.0

            tot_deb += deb
            tot_cred += cred

            entries.append(TrialBalanceEntry(
                account_code=acc.code,
                account_name=acc.name,
                account_type=acc.type,
                debit_balance=round(deb, 2),
                credit_balance=round(cred, 2),
            ))

        is_balanced = abs(tot_deb - tot_cred) < 0.01

        return TrialBalanceReport(
            as_of_date=as_of_date,
            entries=entries,
            total_debits=round(tot_deb, 2),
            total_credits=round(tot_cred, 2),
            is_balanced=is_balanced,
        )

    def generate_financial_statements(
        self,
        period_start: str = "2026-01-01",
        period_end: str = "2026-10-15",
    ) -> FinancialStatementReport:
        """Generate comprehensive Profit & Loss (P&L) and Balance Sheet."""
        self.coa.recalculate_all_balances()
        accounts = self.coa.list_accounts()

        tot_rev = 0.0
        tot_cogs = 0.0
        tot_opex = 0.0
        tot_assets = 0.0
        tot_liab = 0.0
        tot_equity = 0.0

        rev_breakdown: Dict[str, float] = {}
        cogs_breakdown: Dict[str, float] = {}
        opex_breakdown: Dict[str, float] = {}

        for acc in accounts:
            bal = acc.balance
            # Income Statement Items
            if acc.type == TYPE_REVENUE:
                tot_rev += bal
                rev_breakdown[acc.name] = round(bal, 2)
            elif acc.type == TYPE_EXPENSE:
                if acc.code.startswith("5"):  # COGS
                    tot_cogs += bal
                    cogs_breakdown[acc.name] = round(bal, 2)
                else:  # OpEx
                    tot_opex += bal
                    opex_breakdown[acc.name] = round(bal, 2)

            # Balance Sheet Items
            elif acc.type == TYPE_ASSET:
                tot_assets += bal
            elif acc.type == TYPE_LIABILITY:
                tot_liab += bal
            elif acc.type == TYPE_EQUITY:
                tot_equity += bal

        gross_profit = tot_rev - tot_cogs
        net_income = gross_profit - tot_opex

        # In balance sheet: Equity includes historical owner equity + current period Net Income
        effective_equity = tot_equity + net_income
        bs_balanced = abs(tot_assets - (tot_liab + effective_equity)) < 0.01

        return FinancialStatementReport(
            period_start=period_start,
            period_end=period_end,
            total_revenue=round(tot_rev, 2),
            total_cogs=round(tot_cogs, 2),
            gross_profit=round(gross_profit, 2),
            operating_expenses=round(tot_opex, 2),
            net_income=round(net_income, 2),
            revenue_breakdown=rev_breakdown,
            cogs_breakdown=cogs_breakdown,
            opex_breakdown=opex_breakdown,
            total_assets=round(tot_assets, 2),
            total_liabilities=round(tot_liab, 2),
            total_equity=round(effective_equity, 2),
            is_balance_sheet_balanced=bs_balanced,
        )

    def generate_tax_schedule(self) -> Dict[str, any]:
        """Generate corporate tax deductibility schedule."""
        self.coa.recalculate_all_balances()
        accounts = self.coa.list_accounts()

        deductible_100: Dict[str, float] = {}
        deductible_50: Dict[str, float] = {}
        total_deductible = 0.0

        for acc in accounts:
            if acc.type == TYPE_EXPENSE:
                if "meals" in acc.name.lower() or "entertainment" in acc.name.lower():
                    # Meals & Entertainment are 50% deductible under IRS rules
                    deductible_50[acc.name] = round(acc.balance * 0.5, 2)
                    total_deductible += acc.balance * 0.5
                else:
                    # 100% ordinary & necessary business expenses
                    deductible_100[acc.name] = round(acc.balance, 2)
                    total_deductible += acc.balance

        return {
            "fully_deductible_expenses": deductible_100,
            "partially_deductible_50pct": deductible_50,
            "total_estimated_tax_deductions": round(total_deductible, 2),
        }
