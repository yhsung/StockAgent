"""Financial statement data fetcher from Yahoo Finance and TWSE."""

import logging
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


@dataclass
class FinancialData:
    """Financial statement data for a stock."""

    stock_code: str
    year: int
    quarter: int  # 0 for annual, 1-4 for quarterly

    # Income Statement
    revenue: int | None = None
    gross_profit: int | None = None
    operating_income: int | None = None
    net_income: int | None = None
    eps: Decimal | None = None

    # Balance Sheet
    total_assets: int | None = None
    total_liabilities: int | None = None
    total_equity: int | None = None
    current_assets: int | None = None
    current_liabilities: int | None = None
    long_term_debt: int | None = None
    shares_outstanding: int | None = None
    book_value_per_share: Decimal | None = None

    # Cash Flow
    operating_cash_flow: int | None = None
    investing_cash_flow: int | None = None
    financing_cash_flow: int | None = None
    free_cash_flow: int | None = None


class FinancialFetcher:
    """Fetch financial statements from Yahoo Finance."""

    @staticmethod
    def _get_ticker(code: str) -> str:
        """Convert Taiwan stock code to Yahoo Finance ticker."""
        if code.startswith("6") or len(code) > 4:
            return f"{code}.TWO"
        return f"{code}.TW"

    @staticmethod
    def _safe_int(value: Any) -> int | None:
        """Safely convert value to int."""
        if value is None or pd.isna(value):
            return None
        try:
            return int(value)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _safe_decimal(value: Any) -> Decimal | None:
        """Safely convert value to Decimal."""
        if value is None or pd.isna(value):
            return None
        try:
            return Decimal(str(float(value)))
        except (ValueError, TypeError):
            return None

    def fetch_financials(self, code: str) -> list[FinancialData]:
        """Fetch financial data for a stock from Yahoo Finance."""
        try:
            ticker = yf.Ticker(self._get_ticker(code))
            
            # Get financial statements
            income_stmt = ticker.income_stmt
            balance_sheet = ticker.balance_sheet
            cashflow = ticker.cashflow
            info = ticker.info

            if income_stmt.empty:
                logger.warning(f"No financial data available for {code}")
                return []

            results = []
            
            # Process each column (date) in the financial statements
            for col in income_stmt.columns:
                year = col.year
                # Determine quarter from the date
                quarter = (col.month - 1) // 3 + 1 if col.month else 0

                financial = FinancialData(
                    stock_code=code,
                    year=year,
                    quarter=quarter,
                )

                # Income Statement
                if "Total Revenue" in income_stmt.index:
                    financial.revenue = self._safe_int(income_stmt.loc["Total Revenue", col])
                elif "Operating Revenue" in income_stmt.index:
                    financial.revenue = self._safe_int(income_stmt.loc["Operating Revenue", col])

                if "Gross Profit" in income_stmt.index:
                    financial.gross_profit = self._safe_int(income_stmt.loc["Gross Profit", col])

                if "Operating Income" in income_stmt.index:
                    financial.operating_income = self._safe_int(
                        income_stmt.loc["Operating Income", col]
                    )

                if "Net Income" in income_stmt.index:
                    financial.net_income = self._safe_int(income_stmt.loc["Net Income", col])

                if "Basic EPS" in income_stmt.index:
                    financial.eps = self._safe_decimal(income_stmt.loc["Basic EPS", col])
                elif "Diluted EPS" in income_stmt.index:
                    financial.eps = self._safe_decimal(income_stmt.loc["Diluted EPS", col])

                # Balance Sheet
                if not balance_sheet.empty and col in balance_sheet.columns:
                    if "Total Assets" in balance_sheet.index:
                        financial.total_assets = self._safe_int(
                            balance_sheet.loc["Total Assets", col]
                        )

                    if "Total Liabilities Net Minority Interest" in balance_sheet.index:
                        financial.total_liabilities = self._safe_int(
                            balance_sheet.loc["Total Liabilities Net Minority Interest", col]
                        )
                    elif "Total Liab" in balance_sheet.index:
                        financial.total_liabilities = self._safe_int(
                            balance_sheet.loc["Total Liab", col]
                        )

                    if "Stockholders Equity" in balance_sheet.index:
                        financial.total_equity = self._safe_int(
                            balance_sheet.loc["Stockholders Equity", col]
                        )
                    elif "Total Equity Gross Minority Interest" in balance_sheet.index:
                        financial.total_equity = self._safe_int(
                            balance_sheet.loc["Total Equity Gross Minority Interest", col]
                        )

                    if "Current Assets" in balance_sheet.index:
                        financial.current_assets = self._safe_int(
                            balance_sheet.loc["Current Assets", col]
                        )

                    if "Current Liabilities" in balance_sheet.index:
                        financial.current_liabilities = self._safe_int(
                            balance_sheet.loc["Current Liabilities", col]
                        )

                    if "Long Term Debt" in balance_sheet.index:
                        financial.long_term_debt = self._safe_int(
                            balance_sheet.loc["Long Term Debt", col]
                        )

                    if "Ordinary Shares Number" in balance_sheet.index:
                        financial.shares_outstanding = self._safe_int(
                            balance_sheet.loc["Ordinary Shares Number", col]
                        )

                    # Calculate book value per share
                    if financial.total_equity and financial.shares_outstanding:
                        financial.book_value_per_share = Decimal(
                            str(financial.total_equity / financial.shares_outstanding)
                        )

                # Cash Flow
                if not cashflow.empty and col in cashflow.columns:
                    if "Operating Cash Flow" in cashflow.index:
                        financial.operating_cash_flow = self._safe_int(
                            cashflow.loc["Operating Cash Flow", col]
                        )

                    if "Investing Cash Flow" in cashflow.index:
                        financial.investing_cash_flow = self._safe_int(
                            cashflow.loc["Investing Cash Flow", col]
                        )

                    if "Financing Cash Flow" in cashflow.index:
                        financial.financing_cash_flow = self._safe_int(
                            cashflow.loc["Financing Cash Flow", col]
                        )

                    if "Free Cash Flow" in cashflow.index:
                        financial.free_cash_flow = self._safe_int(
                            cashflow.loc["Free Cash Flow", col]
                        )
                    elif financial.operating_cash_flow:
                        # Calculate FCF if not available
                        capex = 0
                        if "Capital Expenditure" in cashflow.index:
                            capex = self._safe_int(cashflow.loc["Capital Expenditure", col]) or 0
                        financial.free_cash_flow = financial.operating_cash_flow + capex

                results.append(financial)

            # Sort by year and quarter (most recent first)
            results.sort(key=lambda x: (x.year, x.quarter), reverse=True)
            
            logger.info(f"Fetched {len(results)} financial records for {code}")
            return results

        except Exception as e:
            logger.error(f"Error fetching financials for {code}: {e}")
            return []

    def fetch_key_stats(self, code: str) -> dict[str, Any]:
        """Fetch key statistics for quick metrics calculation."""
        try:
            ticker = yf.Ticker(self._get_ticker(code))
            info = ticker.info

            return {
                "code": code,
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "pb_ratio": info.get("priceToBook"),
                "ps_ratio": info.get("priceToSalesTrailing12Months"),
                "dividend_yield": info.get("dividendYield"),
                "payout_ratio": info.get("payoutRatio"),
                "roe": info.get("returnOnEquity"),
                "roa": info.get("returnOnAssets"),
                "profit_margin": info.get("profitMargins"),
                "operating_margin": info.get("operatingMargins"),
                "gross_margin": info.get("grossMargins"),
                "debt_to_equity": info.get("debtToEquity"),
                "current_ratio": info.get("currentRatio"),
                "quick_ratio": info.get("quickRatio"),
                "revenue_growth": info.get("revenueGrowth"),
                "earnings_growth": info.get("earningsGrowth"),
                "book_value": info.get("bookValue"),
                "eps_trailing": info.get("trailingEps"),
                "eps_forward": info.get("forwardEps"),
                "shares_outstanding": info.get("sharesOutstanding"),
                "market_cap": info.get("marketCap"),
                "enterprise_value": info.get("enterpriseValue"),
                "52_week_high": info.get("fiftyTwoWeekHigh"),
                "52_week_low": info.get("fiftyTwoWeekLow"),
                "50_day_avg": info.get("fiftyDayAverage"),
                "200_day_avg": info.get("twoHundredDayAverage"),
            }
        except Exception as e:
            logger.error(f"Error fetching key stats for {code}: {e}")
            return {"code": code, "error": str(e)}
