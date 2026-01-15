"""Data synchronization service for fetching and storing stock data."""

import logging
from datetime import date, timedelta

from sqlalchemy.orm import Session

from stockagent.data.database import DatabaseSession, init_database
from stockagent.data.models import Dividend, PriceHistory, Stock
from stockagent.data.stock_fetcher import StockDataFetcher

logger = logging.getLogger(__name__)


class DataSyncService:
    """Service for syncing stock data to database."""

    def __init__(self, session_factory=None):
        """Initialize the sync service."""
        self.fetcher = StockDataFetcher()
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
