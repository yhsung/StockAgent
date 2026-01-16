"""Stock screener for filtering value stocks."""

from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy.orm import Session

from stockagent.analysis.metrics import ValueMetricsCalculator, ValueMetricsResult
from stockagent.data.models import Stock


@dataclass
class ScreenCriteria:
    """Screening criteria for value stocks."""

    # Valuation limits
    max_pe_ratio: Decimal | None = Decimal("15")
    max_pb_ratio: Decimal | None = Decimal("1.5")
    min_dividend_yield: Decimal | None = Decimal("0.04")  # 4%

    # Profitability requirements
    min_roe: Decimal | None = Decimal("0.12")  # 12%
    min_roa: Decimal | None = None
    min_gross_margin: Decimal | None = None
    min_operating_margin: Decimal | None = None
    min_net_margin: Decimal | None = None

    # Financial health
    max_debt_to_equity: Decimal | None = Decimal("0.8")  # 80%
    min_current_ratio: Decimal | None = Decimal("1.2")

    # Growth
    min_revenue_growth: Decimal | None = None
    min_earnings_growth: Decimal | None = Decimal("0")  # > 0%
    max_peg_ratio: Decimal | None = None

    # Value score
    min_value_score: Decimal | None = Decimal("50")

    # Industries to include/exclude
    include_industries: list[str] = field(default_factory=list)
    exclude_industries: list[str] = field(default_factory=list)

    # Market filter (supports both English and Chinese market names)
    markets: list[str] = field(default_factory=lambda: ["TWSE", "TPEx", "上市", "上櫃"])


@dataclass
class ScreenResult:
    """Result of stock screening."""

    metrics: ValueMetricsResult
    passes_all_criteria: bool
    failed_criteria: list[str]


class StockScreener:
    """Screen stocks based on value investing criteria."""

    def __init__(self, session: Session):
        """Initialize screener with database session."""
        self.session = session
        self.calculator = ValueMetricsCalculator(session)

    def screen_stock(
        self, stock: Stock, criteria: ScreenCriteria
    ) -> ScreenResult | None:
        """Screen a single stock against criteria."""
        # Check market filter
        if stock.market not in criteria.markets:
            return None

        # Check industry filters
        if criteria.include_industries:
            if stock.industry not in criteria.include_industries:
                return None
        if criteria.exclude_industries:
            if stock.industry in criteria.exclude_industries:
                return None

        # Calculate metrics
        metrics = self.calculator.calculate_metrics(stock.code)
        if not metrics:
            return None

        # Require at least price and some financial data
        if not metrics.current_price:
            return None
        if not metrics.pe_ratio and not metrics.value_score:
            return None

        # Check against criteria
        failed_criteria = []

        # Valuation checks
        if criteria.max_pe_ratio and metrics.pe_ratio:
            if metrics.pe_ratio > criteria.max_pe_ratio:
                failed_criteria.append(f"PE ({metrics.pe_ratio:.1f} > {criteria.max_pe_ratio})")

        if criteria.max_pb_ratio and metrics.pb_ratio:
            if metrics.pb_ratio > criteria.max_pb_ratio:
                failed_criteria.append(f"PB ({metrics.pb_ratio:.2f} > {criteria.max_pb_ratio})")

        if criteria.min_dividend_yield and metrics.dividend_yield:
            if metrics.dividend_yield < criteria.min_dividend_yield:
                failed_criteria.append(
                    f"Dividend Yield ({metrics.dividend_yield*100:.1f}% < "
                    f"{criteria.min_dividend_yield*100}%)"
                )

        # Profitability checks
        if criteria.min_roe and metrics.roe:
            if metrics.roe < criteria.min_roe:
                failed_criteria.append(
                    f"ROE ({metrics.roe*100:.1f}% < {criteria.min_roe*100}%)"
                )

        if criteria.min_roa and metrics.roa:
            if metrics.roa < criteria.min_roa:
                failed_criteria.append(
                    f"ROA ({metrics.roa*100:.1f}% < {criteria.min_roa*100}%)"
                )

        if criteria.min_gross_margin and metrics.gross_margin:
            if metrics.gross_margin < criteria.min_gross_margin:
                failed_criteria.append(
                    f"Gross Margin ({metrics.gross_margin*100:.1f}% < "
                    f"{criteria.min_gross_margin*100}%)"
                )

        if criteria.min_operating_margin and metrics.operating_margin:
            if metrics.operating_margin < criteria.min_operating_margin:
                failed_criteria.append(
                    f"Operating Margin ({metrics.operating_margin*100:.1f}% < "
                    f"{criteria.min_operating_margin*100}%)"
                )

        if criteria.min_net_margin and metrics.net_margin:
            if metrics.net_margin < criteria.min_net_margin:
                failed_criteria.append(
                    f"Net Margin ({metrics.net_margin*100:.1f}% < {criteria.min_net_margin*100}%)"
                )

        # Financial health checks
        if criteria.max_debt_to_equity and metrics.debt_to_equity is not None:
            if metrics.debt_to_equity > criteria.max_debt_to_equity:
                failed_criteria.append(
                    f"D/E ({metrics.debt_to_equity*100:.0f}% > {criteria.max_debt_to_equity*100}%)"
                )

        if criteria.min_current_ratio and metrics.current_ratio:
            if metrics.current_ratio < criteria.min_current_ratio:
                failed_criteria.append(
                    f"Current Ratio ({metrics.current_ratio:.2f} < {criteria.min_current_ratio})"
                )

        # Growth checks
        if criteria.min_revenue_growth and metrics.revenue_growth_yoy:
            if metrics.revenue_growth_yoy < criteria.min_revenue_growth:
                failed_criteria.append(
                    f"Revenue Growth ({metrics.revenue_growth_yoy*100:.1f}% < "
                    f"{criteria.min_revenue_growth*100}%)"
                )

        if criteria.min_earnings_growth and metrics.earnings_growth_yoy:
            if metrics.earnings_growth_yoy < criteria.min_earnings_growth:
                failed_criteria.append(
                    f"Earnings Growth ({metrics.earnings_growth_yoy*100:.1f}% < "
                    f"{criteria.min_earnings_growth*100}%)"
                )

        if criteria.max_peg_ratio and metrics.peg_ratio:
            if metrics.peg_ratio > criteria.max_peg_ratio:
                failed_criteria.append(
                    f"PEG ({metrics.peg_ratio:.2f} > {criteria.max_peg_ratio})"
                )

        # Value score check
        if criteria.min_value_score and metrics.value_score:
            if metrics.value_score < criteria.min_value_score:
                failed_criteria.append(
                    f"Value Score ({metrics.value_score:.0f} < {criteria.min_value_score})"
                )

        return ScreenResult(
            metrics=metrics,
            passes_all_criteria=len(failed_criteria) == 0,
            failed_criteria=failed_criteria,
        )

    def screen_all(
        self,
        criteria: ScreenCriteria | None = None,
        limit: int | None = None,
    ) -> list[ScreenResult]:
        """Screen all stocks against criteria."""
        if criteria is None:
            criteria = ScreenCriteria()

        # Get all active stocks
        stocks = self.session.query(Stock).filter_by(is_active=True).all()

        results = []
        for stock in stocks:
            result = self.screen_stock(stock, criteria)
            if result and result.passes_all_criteria:
                results.append(result)

        # Sort by value score (descending)
        results.sort(
            key=lambda r: r.metrics.value_score or Decimal("0"),
            reverse=True,
        )

        if limit:
            results = results[:limit]

        return results

    def rank_by_value(
        self,
        stock_codes: list[str] | None = None,
        limit: int = 50,
    ) -> list[ValueMetricsResult]:
        """Rank stocks by value score."""
        if stock_codes:
            stocks = (
                self.session.query(Stock)
                .filter(Stock.code.in_(stock_codes))
                .all()
            )
        else:
            stocks = self.session.query(Stock).filter_by(is_active=True).all()

        results = []
        for stock in stocks:
            metrics = self.calculator.calculate_metrics(stock.code)
            if metrics and metrics.value_score:
                results.append(metrics)

        # Sort by value score (descending)
        results.sort(key=lambda m: m.value_score or Decimal("0"), reverse=True)

        return results[:limit]


# Preset screening strategies
def get_deep_value_criteria() -> ScreenCriteria:
    """Deep value: very low valuation, high yield."""
    return ScreenCriteria(
        max_pe_ratio=Decimal("12"),
        max_pb_ratio=Decimal("1.3"),
        min_dividend_yield=Decimal("0.04"),  # 4%
        min_roe=Decimal("0.08"),
        max_debt_to_equity=None,  # Don't filter on debt for financials
        min_current_ratio=None,
        min_earnings_growth=None,
        min_value_score=Decimal("40"),
    )


def get_quality_value_criteria() -> ScreenCriteria:
    """Quality value: good profitability with reasonable valuation."""
    return ScreenCriteria(
        max_pe_ratio=Decimal("25"),
        max_pb_ratio=Decimal("3.0"),
        min_dividend_yield=Decimal("0.02"),  # 2%
        min_roe=Decimal("0.12"),
        min_net_margin=None,
        max_debt_to_equity=None,
        min_earnings_growth=None,
        min_value_score=Decimal("30"),
    )


def get_dividend_champion_criteria() -> ScreenCriteria:
    """Dividend champions: high yield, sustainable payout."""
    return ScreenCriteria(
        max_pe_ratio=Decimal("20"),
        max_pb_ratio=None,
        min_dividend_yield=Decimal("0.04"),  # 4%
        min_roe=Decimal("0.08"),
        max_debt_to_equity=None,
        min_current_ratio=None,
        min_earnings_growth=None,
        min_value_score=Decimal("30"),
    )


def get_growth_at_value_criteria() -> ScreenCriteria:
    """GARP-style: growth at reasonable price."""
    return ScreenCriteria(
        max_pe_ratio=Decimal("30"),
        max_pb_ratio=None,
        min_dividend_yield=None,
        min_roe=Decimal("0.15"),
        min_earnings_growth=None,
        min_revenue_growth=None,
        max_debt_to_equity=None,
        min_value_score=Decimal("25"),
    )


def get_all_stocks_criteria() -> ScreenCriteria:
    """Show all stocks with financial data (minimal filtering)."""
    return ScreenCriteria(
        max_pe_ratio=None,
        max_pb_ratio=None,
        min_dividend_yield=None,
        min_roe=None,
        max_debt_to_equity=None,
        min_current_ratio=None,
        min_earnings_growth=None,
        min_value_score=Decimal("1"),
    )

