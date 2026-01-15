"""Financial metrics calculator for value investing analysis."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from stockagent.data.models import Dividend, FinancialStatement, PriceHistory, Stock


@dataclass
class ValueMetricsResult:
    """Container for calculated value metrics."""

    # Identification
    stock_code: str
    stock_name: str
    calculation_date: str

    # Price data
    current_price: Decimal | None = None

    # Valuation Metrics
    pe_ratio: Decimal | None = None
    pb_ratio: Decimal | None = None
    ps_ratio: Decimal | None = None
    dividend_yield: Decimal | None = None
    peg_ratio: Decimal | None = None

    # Profitability Metrics
    roe: Decimal | None = None
    roa: Decimal | None = None
    gross_margin: Decimal | None = None
    operating_margin: Decimal | None = None
    net_margin: Decimal | None = None

    # Financial Health
    debt_to_equity: Decimal | None = None
    current_ratio: Decimal | None = None
    quick_ratio: Decimal | None = None

    # Growth
    revenue_growth_yoy: Decimal | None = None
    earnings_growth_yoy: Decimal | None = None

    # Cash Flow
    free_cash_flow: Decimal | None = None
    fcf_per_share: Decimal | None = None

    # Value Score (0-100)
    value_score: Decimal | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "stock_code": self.stock_code,
            "stock_name": self.stock_name,
            "calculation_date": self.calculation_date,
            "current_price": float(self.current_price) if self.current_price else None,
            "pe_ratio": float(self.pe_ratio) if self.pe_ratio else None,
            "pb_ratio": float(self.pb_ratio) if self.pb_ratio else None,
            "ps_ratio": float(self.ps_ratio) if self.ps_ratio else None,
            "dividend_yield": float(self.dividend_yield) if self.dividend_yield else None,
            "peg_ratio": float(self.peg_ratio) if self.peg_ratio else None,
            "roe": float(self.roe) if self.roe else None,
            "roa": float(self.roa) if self.roa else None,
            "gross_margin": float(self.gross_margin) if self.gross_margin else None,
            "operating_margin": float(self.operating_margin) if self.operating_margin else None,
            "net_margin": float(self.net_margin) if self.net_margin else None,
            "debt_to_equity": float(self.debt_to_equity) if self.debt_to_equity else None,
            "current_ratio": float(self.current_ratio) if self.current_ratio else None,
            "revenue_growth_yoy": (
                float(self.revenue_growth_yoy) if self.revenue_growth_yoy else None
            ),
            "earnings_growth_yoy": (
                float(self.earnings_growth_yoy) if self.earnings_growth_yoy else None
            ),
            "free_cash_flow": float(self.free_cash_flow) if self.free_cash_flow else None,
            "value_score": float(self.value_score) if self.value_score else None,
        }


class ValueMetricsCalculator:
    """Calculate value investing metrics for stocks."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def calculate_metrics(self, stock_code: str) -> ValueMetricsResult | None:
        """Calculate all value metrics for a stock."""
        stock = self.session.query(Stock).filter_by(code=stock_code).first()
        if not stock:
            return None

        # Get latest price
        latest_price = (
            self.session.query(PriceHistory)
            .filter_by(stock_id=stock.id)
            .order_by(PriceHistory.date.desc())
            .first()
        )

        # Get latest financial data
        latest_financial = (
            self.session.query(FinancialStatement)
            .filter_by(stock_id=stock.id)
            .order_by(FinancialStatement.year.desc(), FinancialStatement.quarter.desc())
            .first()
        )

        # Get previous year financial for growth calculation
        prev_year_financial = None
        if latest_financial:
            prev_year_financial = (
                self.session.query(FinancialStatement)
                .filter_by(
                    stock_id=stock.id,
                    year=latest_financial.year - 1,
                    quarter=latest_financial.quarter,
                )
                .first()
            )

        # Get dividend data
        latest_dividend = (
            self.session.query(Dividend)
            .filter_by(stock_id=stock.id)
            .order_by(Dividend.year.desc())
            .first()
        )

        result = ValueMetricsResult(
            stock_code=stock.code,
            stock_name=stock.name,
            calculation_date=str(latest_price.date) if latest_price else "",
            current_price=latest_price.close if latest_price else None,
        )

        if latest_price and latest_financial:
            self._calculate_valuation_metrics(result, latest_price, latest_financial)
            self._calculate_profitability_metrics(result, latest_financial)
            self._calculate_financial_health_metrics(result, latest_financial)

            if prev_year_financial:
                self._calculate_growth_metrics(result, latest_financial, prev_year_financial)

        if latest_dividend and latest_price:
            self._calculate_dividend_yield(result, latest_price, latest_dividend)

        # Calculate composite value score
        result.value_score = self._calculate_value_score(result)

        return result

    def _calculate_valuation_metrics(
        self,
        result: ValueMetricsResult,
        price: PriceHistory,
        financial: FinancialStatement,
    ) -> None:
        """Calculate valuation ratios."""
        if financial.eps and financial.eps > 0:
            result.pe_ratio = Decimal(str(price.close)) / financial.eps

        if financial.book_value_per_share and financial.book_value_per_share > 0:
            result.pb_ratio = Decimal(str(price.close)) / financial.book_value_per_share

        # P/S ratio (price to sales per share)
        if financial.revenue and financial.shares_outstanding:
            revenue_per_share = Decimal(financial.revenue) / financial.shares_outstanding
            if revenue_per_share > 0:
                result.ps_ratio = Decimal(str(price.close)) / revenue_per_share

    def _calculate_profitability_metrics(
        self,
        result: ValueMetricsResult,
        financial: FinancialStatement,
    ) -> None:
        """Calculate profitability ratios."""
        # ROE = Net Income / Total Equity
        if financial.net_income and financial.total_equity and financial.total_equity > 0:
            result.roe = Decimal(str(financial.net_income)) / Decimal(
                str(financial.total_equity)
            )

        # ROA = Net Income / Total Assets
        if financial.net_income and financial.total_assets and financial.total_assets > 0:
            result.roa = Decimal(str(financial.net_income)) / Decimal(
                str(financial.total_assets)
            )

        # Gross Margin = Gross Profit / Revenue
        if financial.gross_profit and financial.revenue and financial.revenue > 0:
            result.gross_margin = Decimal(str(financial.gross_profit)) / Decimal(
                str(financial.revenue)
            )

        # Operating Margin = Operating Income / Revenue
        if financial.operating_income and financial.revenue and financial.revenue > 0:
            result.operating_margin = Decimal(str(financial.operating_income)) / Decimal(
                str(financial.revenue)
            )

        # Net Margin = Net Income / Revenue
        if financial.net_income and financial.revenue and financial.revenue > 0:
            result.net_margin = Decimal(str(financial.net_income)) / Decimal(
                str(financial.revenue)
            )

    def _calculate_financial_health_metrics(
        self,
        result: ValueMetricsResult,
        financial: FinancialStatement,
    ) -> None:
        """Calculate financial health ratios."""
        # Debt to Equity = Total Liabilities / Total Equity
        if (
            financial.total_liabilities
            and financial.total_equity
            and financial.total_equity > 0
        ):
            result.debt_to_equity = Decimal(str(financial.total_liabilities)) / Decimal(
                str(financial.total_equity)
            )

        # Current Ratio = Current Assets / Current Liabilities
        if (
            financial.current_assets
            and financial.current_liabilities
            and financial.current_liabilities > 0
        ):
            result.current_ratio = Decimal(str(financial.current_assets)) / Decimal(
                str(financial.current_liabilities)
            )

        # Free Cash Flow
        if financial.free_cash_flow:
            result.free_cash_flow = Decimal(str(financial.free_cash_flow))
            if financial.shares_outstanding and financial.shares_outstanding > 0:
                result.fcf_per_share = result.free_cash_flow / Decimal(
                    str(financial.shares_outstanding)
                )

    def _calculate_growth_metrics(
        self,
        result: ValueMetricsResult,
        current: FinancialStatement,
        previous: FinancialStatement,
    ) -> None:
        """Calculate year-over-year growth metrics."""
        # Revenue Growth
        if current.revenue and previous.revenue and previous.revenue > 0:
            result.revenue_growth_yoy = (
                Decimal(str(current.revenue - previous.revenue))
                / Decimal(str(previous.revenue))
            )

        # Earnings Growth
        if current.net_income and previous.net_income and previous.net_income > 0:
            result.earnings_growth_yoy = (
                Decimal(str(current.net_income - previous.net_income))
                / Decimal(str(previous.net_income))
            )

        # PEG Ratio
        if (
            result.pe_ratio
            and result.earnings_growth_yoy
            and result.earnings_growth_yoy > 0
        ):
            # PEG = PE / (Earnings Growth Rate * 100)
            result.peg_ratio = result.pe_ratio / (result.earnings_growth_yoy * 100)

    def _calculate_dividend_yield(
        self,
        result: ValueMetricsResult,
        price: PriceHistory,
        dividend: Dividend,
    ) -> None:
        """Calculate dividend yield."""
        if dividend.cash_dividend and price.close and price.close > 0:
            result.dividend_yield = dividend.cash_dividend / price.close

    def _calculate_value_score(self, result: ValueMetricsResult) -> Decimal:
        """
        Calculate composite value score (0-100).

        Scoring criteria for Taiwan value stocks:
        - Low P/E (< 15): up to 20 points
        - Low P/B (< 1.5): up to 15 points
        - High Dividend Yield (> 4%): up to 20 points
        - High ROE (> 15%): up to 15 points
        - Low Debt/Equity (< 50%): up to 10 points
        - Positive earnings growth: up to 10 points
        - High current ratio (> 1.5): up to 10 points
        """
        score = Decimal("0")

        # P/E Score (max 20 points)
        if result.pe_ratio:
            if result.pe_ratio < 8:
                score += 20
            elif result.pe_ratio < 12:
                score += 15
            elif result.pe_ratio < 15:
                score += 10
            elif result.pe_ratio < 20:
                score += 5

        # P/B Score (max 15 points)
        if result.pb_ratio:
            if result.pb_ratio < 0.8:
                score += 15
            elif result.pb_ratio < 1.0:
                score += 12
            elif result.pb_ratio < 1.5:
                score += 8
            elif result.pb_ratio < 2.0:
                score += 4

        # Dividend Yield Score (max 20 points)
        if result.dividend_yield:
            yield_pct = result.dividend_yield * 100
            if yield_pct > 6:
                score += 20
            elif yield_pct > 5:
                score += 16
            elif yield_pct > 4:
                score += 12
            elif yield_pct > 3:
                score += 8
            elif yield_pct > 2:
                score += 4

        # ROE Score (max 15 points)
        if result.roe:
            roe_pct = result.roe * 100
            if roe_pct > 20:
                score += 15
            elif roe_pct > 15:
                score += 12
            elif roe_pct > 12:
                score += 8
            elif roe_pct > 8:
                score += 4

        # Debt/Equity Score (max 10 points)
        if result.debt_to_equity is not None:
            de_pct = result.debt_to_equity * 100
            if de_pct < 30:
                score += 10
            elif de_pct < 50:
                score += 8
            elif de_pct < 80:
                score += 5
            elif de_pct < 100:
                score += 2

        # Earnings Growth Score (max 10 points)
        if result.earnings_growth_yoy:
            growth_pct = result.earnings_growth_yoy * 100
            if growth_pct > 20:
                score += 10
            elif growth_pct > 10:
                score += 7
            elif growth_pct > 0:
                score += 4

        # Current Ratio Score (max 10 points)
        if result.current_ratio:
            if result.current_ratio > 2.0:
                score += 10
            elif result.current_ratio > 1.5:
                score += 7
            elif result.current_ratio > 1.2:
                score += 4
            elif result.current_ratio > 1.0:
                score += 2

        return score


def calculate_stock_metrics(session: Session, stock_code: str) -> ValueMetricsResult | None:
    """Convenience function to calculate metrics for a single stock."""
    calculator = ValueMetricsCalculator(session)
    return calculator.calculate_metrics(stock_code)
