"""Data synchronization service for fetching and storing stock data."""

import logging
from datetime import date, timedelta

from sqlalchemy.orm import Session

from stockagent.data.database import DatabaseSession, init_database
from stockagent.data.models import Dividend, FinancialStatement, PriceHistory, Stock
from stockagent.data.stock_fetcher import StockDataFetcher
from stockagent.data.financial_fetcher import FinancialFetcher

logger = logging.getLogger(__name__)


class DataSyncService:
    """Service for syncing stock data to database."""

    def __init__(self, session_factory=None):
        """Initialize the sync service."""
        self.fetcher = StockDataFetcher()
        self.financial_fetcher = FinancialFetcher()
        self.session_factory = session_factory

    def _get_session(self) -> Session:
        """Get database session."""
        if self.session_factory:
            return self.session_factory()
        return DatabaseSession().__enter__()

    def sync_stock_list(self) -> int:
        """Sync all stock codes to database. Returns count of new stocks."""
        stocks = self.fetcher.get_all_stocks()
        new_count = 0

        with DatabaseSession(self.session_factory) as session:
            for stock_info in stocks:
                existing = session.query(Stock).filter_by(code=stock_info.code).first()
                if not existing:
                    stock = Stock(
                        code=stock_info.code,
                        name=stock_info.name,
                        market=stock_info.market,
                        industry=stock_info.industry,
                    )
                    session.add(stock)
                    new_count += 1
                else:
                    # Update existing stock info
                    existing.name = stock_info.name
                    existing.industry = stock_info.industry

        logger.info(f"Synced stock list: {len(stocks)} total, {new_count} new")
        return new_count

    def sync_prices(
        self,
        code: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> int:
        """Sync price history for a stock. Returns count of new records."""
        if end_date is None:
            end_date = date.today()
        if start_date is None:
            start_date = end_date - timedelta(days=365)

        prices = self.fetcher.get_historical_prices(code, start_date, end_date)
        new_count = 0

        with DatabaseSession(self.session_factory) as session:
            stock = session.query(Stock).filter_by(code=code).first()
            if not stock:
                logger.warning(f"Stock {code} not found in database")
                return 0

            for price_data in prices:
                existing = (
                    session.query(PriceHistory)
                    .filter_by(stock_id=stock.id, date=price_data.date)
                    .first()
                )
                if not existing:
                    price = PriceHistory(
                        stock_id=stock.id,
                        date=price_data.date,
                        open=price_data.open,
                        high=price_data.high,
                        low=price_data.low,
                        close=price_data.close,
                        volume=price_data.volume,
                        turnover=price_data.turnover,
                        transactions=price_data.transactions,
                    )
                    session.add(price)
                    new_count += 1

        logger.info(f"Synced prices for {code}: {len(prices)} fetched, {new_count} new")
        return new_count

    def sync_dividends(self, code: str) -> int:
        """Sync dividend history for a stock. Returns count of new records."""
        dividends = self.fetcher.get_dividends(code)
        new_count = 0

        with DatabaseSession(self.session_factory) as session:
            stock = session.query(Stock).filter_by(code=code).first()
            if not stock:
                logger.warning(f"Stock {code} not found in database")
                return 0

            for div_data in dividends:
                existing = (
                    session.query(Dividend)
                    .filter_by(stock_id=stock.id, year=div_data.year, dividend_type="annual")
                    .first()
                )
                if not existing:
                    dividend = Dividend(
                        stock_id=stock.id,
                        year=div_data.year,
                        cash_dividend=div_data.cash_dividend,
                        stock_dividend=div_data.stock_dividend,
                        ex_dividend_date=div_data.ex_dividend_date,
                        total_dividend=div_data.cash_dividend,
                    )
                    session.add(dividend)
                    new_count += 1

        logger.info(f"Synced dividends for {code}: {len(dividends)} fetched, {new_count} new")
        return new_count

    def sync_financials(self, code: str) -> int:
        """Sync financial statements for a stock. Returns count of new records."""
        financials = self.financial_fetcher.fetch_financials(code)
        new_count = 0

        with DatabaseSession(self.session_factory) as session:
            stock = session.query(Stock).filter_by(code=code).first()
            if not stock:
                logger.warning(f"Stock {code} not found in database")
                return 0

            for fin_data in financials:
                existing = (
                    session.query(FinancialStatement)
                    .filter_by(
                        stock_id=stock.id,
                        year=fin_data.year,
                        quarter=fin_data.quarter,
                    )
                    .first()
                )
                if not existing:
                    financial = FinancialStatement(
                        stock_id=stock.id,
                        year=fin_data.year,
                        quarter=fin_data.quarter,
                        revenue=fin_data.revenue,
                        gross_profit=fin_data.gross_profit,
                        operating_income=fin_data.operating_income,
                        net_income=fin_data.net_income,
                        eps=fin_data.eps,
                        total_assets=fin_data.total_assets,
                        total_liabilities=fin_data.total_liabilities,
                        total_equity=fin_data.total_equity,
                        current_assets=fin_data.current_assets,
                        current_liabilities=fin_data.current_liabilities,
                        long_term_debt=fin_data.long_term_debt,
                        shares_outstanding=fin_data.shares_outstanding,
                        book_value_per_share=fin_data.book_value_per_share,
                        operating_cash_flow=fin_data.operating_cash_flow,
                        investing_cash_flow=fin_data.investing_cash_flow,
                        financing_cash_flow=fin_data.financing_cash_flow,
                        free_cash_flow=fin_data.free_cash_flow,
                    )
                    session.add(financial)
                    new_count += 1
                else:
                    # Update existing record with new data
                    existing.revenue = fin_data.revenue or existing.revenue
                    existing.gross_profit = fin_data.gross_profit or existing.gross_profit
                    existing.operating_income = fin_data.operating_income or existing.operating_income
                    existing.net_income = fin_data.net_income or existing.net_income
                    existing.eps = fin_data.eps or existing.eps
                    existing.total_assets = fin_data.total_assets or existing.total_assets
                    existing.total_liabilities = fin_data.total_liabilities or existing.total_liabilities
                    existing.total_equity = fin_data.total_equity or existing.total_equity
                    existing.current_assets = fin_data.current_assets or existing.current_assets
                    existing.current_liabilities = fin_data.current_liabilities or existing.current_liabilities
                    existing.shares_outstanding = fin_data.shares_outstanding or existing.shares_outstanding
                    existing.book_value_per_share = fin_data.book_value_per_share or existing.book_value_per_share
                    existing.operating_cash_flow = fin_data.operating_cash_flow or existing.operating_cash_flow
                    existing.free_cash_flow = fin_data.free_cash_flow or existing.free_cash_flow

        logger.info(f"Synced financials for {code}: {len(financials)} fetched, {new_count} new")
        return new_count

    def sync_all_for_stock(
        self,
        code: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, int]:
        """Sync all data for a single stock."""
        return {
            "prices": self.sync_prices(code, start_date, end_date),
            "dividends": self.sync_dividends(code),
            "financials": self.sync_financials(code),
        }

    def sync_multiple_stocks(
        self,
        codes: list[str],
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, dict[str, int]]:
        """Sync data for multiple stocks."""
        results = {}
        for code in codes:
            try:
                results[code] = self.sync_all_for_stock(code, start_date, end_date)
            except Exception as e:
                logger.error(f"Error syncing {code}: {e}")
                results[code] = {"error": str(e)}
        return results


def initialize_database():
    """Initialize the database with tables."""
    init_database()
    logger.info("Database initialized")


def sync_stock_data(
    codes: list[str] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
):
    """Main entry point for syncing stock data."""
    initialize_database()
    service = DataSyncService()

    # First, sync stock list
    service.sync_stock_list()

    # If specific codes provided, sync those
    if codes:
        return service.sync_multiple_stocks(codes, start_date, end_date)

    return {"stock_list": "synced"}

