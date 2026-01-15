"""Tests for value metrics calculator."""

from decimal import Decimal
from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from stockagent.analysis.metrics import ValueMetricsCalculator
from stockagent.data.models import Base, Dividend, FinancialStatement, PriceHistory, Stock


@pytest.fixture
def session():
    """Create in-memory database session with test data."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Create test stock
    stock = Stock(
        id=1,
        code="2330",
        name="台積電",
        market="TWSE",
        industry="半導體",
    )
    session.add(stock)

    # Add price data
    price = PriceHistory(
        stock_id=1,
        date=date(2024, 1, 15),
        open=Decimal("580"),
        high=Decimal("585"),
        low=Decimal("575"),
        close=Decimal("580"),
        volume=50000000,
    )
    session.add(price)

    # Add financial data
    financial = FinancialStatement(
        stock_id=1,
        year=2023,
        quarter=4,
        revenue=2000000000,  # 2 trillion
        gross_profit=1000000000,
        operating_income=800000000,
        net_income=700000000,
        eps=Decimal("28"),
        total_assets=5000000000,
        total_liabilities=1500000000,
        total_equity=3500000000,
        book_value_per_share=Decimal("140"),
        current_assets=2000000000,
        current_liabilities=1000000000,
        shares_outstanding=25000000,
    )
    session.add(financial)

    # Add dividend data
    dividend = Dividend(
        stock_id=1,
        year=2023,
        cash_dividend=Decimal("11"),
        stock_dividend=Decimal("0"),
        total_dividend=Decimal("11"),
    )
    session.add(dividend)

    session.commit()
    yield session
    session.close()


class TestValueMetricsCalculator:
    """Tests for ValueMetricsCalculator."""

    def test_calculate_pe_ratio(self, session):
        """Test P/E ratio calculation."""
        calculator = ValueMetricsCalculator(session)
        result = calculator.calculate_metrics("2330")

        assert result is not None
        # PE = 580 / 28 ≈ 20.7
        assert result.pe_ratio is not None
        assert 20 < float(result.pe_ratio) < 21

    def test_calculate_pb_ratio(self, session):
        """Test P/B ratio calculation."""
        calculator = ValueMetricsCalculator(session)
        result = calculator.calculate_metrics("2330")

        assert result is not None
        # PB = 580 / 140 ≈ 4.14
        assert result.pb_ratio is not None
        assert 4 < float(result.pb_ratio) < 5

    def test_calculate_dividend_yield(self, session):
        """Test dividend yield calculation."""
        calculator = ValueMetricsCalculator(session)
        result = calculator.calculate_metrics("2330")

        assert result is not None
        # Yield = 11 / 580 ≈ 1.9%
        assert result.dividend_yield is not None
        assert 0.015 < float(result.dividend_yield) < 0.02

    def test_calculate_roe(self, session):
        """Test ROE calculation."""
        calculator = ValueMetricsCalculator(session)
        result = calculator.calculate_metrics("2330")

        assert result is not None
        # ROE = 700B / 3500B = 20%
        assert result.roe is not None
        assert 0.19 < float(result.roe) < 0.21

    def test_calculate_value_score(self, session):
        """Test value score calculation."""
        calculator = ValueMetricsCalculator(session)
        result = calculator.calculate_metrics("2330")

        assert result is not None
        assert result.value_score is not None
        # Score should be between 0 and 100
        assert 0 <= float(result.value_score) <= 100

    def test_stock_not_found(self, session):
        """Test behavior when stock doesn't exist."""
        calculator = ValueMetricsCalculator(session)
        result = calculator.calculate_metrics("9999")

        assert result is None
