"""Taiwan stock data fetcher using twstock and yfinance."""

import logging
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import twstock
import yfinance as yf

logger = logging.getLogger(__name__)


@dataclass
class StockInfo:
    """Basic stock information."""

    code: str
    name: str
    market: str  # TWSE or TPEx
    industry: str | None = None


@dataclass
class PriceData:
    """Daily price data."""

    date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    turnover: int | None = None
    transactions: int | None = None


@dataclass
class DividendData:
    """Dividend data."""

    year: int
    cash_dividend: Decimal | None
    stock_dividend: Decimal | None
    ex_dividend_date: date | None = None


class TwstockFetcher:
    """Fetch data using twstock library (official TWSE data)."""

    def __init__(self):
        """Initialize twstock fetcher."""
        # Update stock codes cache if needed
        self._codes = twstock.codes

    def get_all_stock_codes(self) -> list[StockInfo]:
        """Get all available stock codes."""
        stocks = []
        for code, info in self._codes.items():
            # Filter for stocks only (not ETFs, warrants, etc.)
            if info.type == "股票":
                stocks.append(
                    StockInfo(
                        code=code,
                        name=info.name,
                        market=info.market,
                        industry=info.group if hasattr(info, "group") else None,
                    )
                )
        return stocks

    def get_stock_info(self, code: str) -> StockInfo | None:
        """Get stock information by code."""
        if code not in self._codes:
            return None
        info = self._codes[code]
        return StockInfo(
            code=code,
            name=info.name,
            market=info.market,
            industry=info.group if hasattr(info, "group") else None,
        )

    def get_realtime_price(self, code: str) -> dict[str, Any] | None:
        """Get real-time stock price."""
        try:
            stock = twstock.realtime.get(code)
            if stock["success"]:
                return {
                    "code": code,
                    "name": stock["info"]["name"],
                    "price": Decimal(str(stock["realtime"]["latest_trade_price"] or 0)),
                    "volume": int(stock["realtime"]["accumulate_trade_volume"] or 0),
                    "time": stock["info"]["time"],
                }
        except Exception as e:
            logger.error(f"Error fetching realtime price for {code}: {e}")
        return None

    def get_historical_prices(
        self, code: str, year: int, month: int
    ) -> list[PriceData]:
        """Get historical price data for a specific month."""
        try:
            stock = twstock.Stock(code)
            data = stock.fetch(year, month)
            
            prices = []
            for row in data:
                prices.append(
                    PriceData(
                        date=row.date.date() if isinstance(row.date, datetime) else row.date,
                        open=Decimal(str(row.open)),
                        high=Decimal(str(row.high)),
                        low=Decimal(str(row.low)),
                        close=Decimal(str(row.close)),
                        volume=int(row.capacity),
                        turnover=int(row.turnover) if row.turnover else None,
                        transactions=int(row.transaction) if row.transaction else None,
                    )
                )
            return prices
        except Exception as e:
            logger.error(f"Error fetching historical prices for {code}: {e}")
            return []

    def get_historical_prices_range(
        self, code: str, start_date: date, end_date: date
    ) -> list[PriceData]:
        """Get historical prices for a date range."""
        prices = []
        current_year = start_date.year
        current_month = start_date.month

        while (current_year, current_month) <= (end_date.year, end_date.month):
            monthly_prices = self.get_historical_prices(code, current_year, current_month)
            for price in monthly_prices:
                if start_date <= price.date <= end_date:
                    prices.append(price)

            # Move to next month
            current_month += 1
            if current_month > 12:
                current_month = 1
                current_year += 1

        return prices


class YFinanceFetcher:
    """Fetch data using yfinance (Yahoo Finance) as fallback."""

    @staticmethod
    def _get_ticker(code: str) -> str:
        """Convert Taiwan stock code to Yahoo Finance ticker."""
        # TWSE stocks use .TW suffix, OTC stocks use .TWO
        if code.startswith("6") or len(code) > 4:
            return f"{code}.TWO"
        return f"{code}.TW"

    def get_stock_info(self, code: str) -> dict[str, Any] | None:
        """Get stock information from Yahoo Finance."""
        try:
            ticker = yf.Ticker(self._get_ticker(code))
            info = ticker.info
            return {
                "code": code,
                "name": info.get("shortName", ""),
                "industry": info.get("industry", ""),
                "sector": info.get("sector", ""),
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "pb_ratio": info.get("priceToBook"),
                "dividend_yield": info.get("dividendYield"),
            }
        except Exception as e:
            logger.error(f"Error fetching stock info for {code}: {e}")
            return None

    def get_historical_prices(
        self, code: str, start_date: date, end_date: date
    ) -> list[PriceData]:
        """Get historical prices from Yahoo Finance."""
        try:
            ticker = yf.Ticker(self._get_ticker(code))
            df = ticker.history(start=start_date, end=end_date)

            prices = []
            for idx, row in df.iterrows():
                prices.append(
                    PriceData(
                        date=idx.date(),
                        open=Decimal(str(row["Open"])),
                        high=Decimal(str(row["High"])),
                        low=Decimal(str(row["Low"])),
                        close=Decimal(str(row["Close"])),
                        volume=int(row["Volume"]),
                    )
                )
            return prices
        except Exception as e:
            logger.error(f"Error fetching historical prices for {code}: {e}")
            return []

    def get_dividends(self, code: str) -> list[DividendData]:
        """Get dividend history from Yahoo Finance."""
        try:
            ticker = yf.Ticker(self._get_ticker(code))
            dividends = ticker.dividends

            dividend_list = []
            for date_idx, amount in dividends.items():
                dividend_list.append(
                    DividendData(
                        year=date_idx.year,
                        cash_dividend=Decimal(str(amount)),
                        stock_dividend=None,
                        ex_dividend_date=date_idx.date(),
                    )
                )
            return dividend_list
        except Exception as e:
            logger.error(f"Error fetching dividends for {code}: {e}")
            return []

    def get_financials(self, code: str) -> dict[str, Any] | None:
        """Get financial statements from Yahoo Finance."""
        try:
            ticker = yf.Ticker(self._get_ticker(code))
            return {
                "income_stmt": ticker.income_stmt,
                "balance_sheet": ticker.balance_sheet,
                "cashflow": ticker.cashflow,
            }
        except Exception as e:
            logger.error(f"Error fetching financials for {code}: {e}")
            return None


class StockDataFetcher:
    """Unified stock data fetcher with fallback support."""

    def __init__(self):
        """Initialize the unified fetcher."""
        self.twstock = TwstockFetcher()
        self.yfinance = YFinanceFetcher()

    def get_all_stocks(self) -> list[StockInfo]:
        """Get all available Taiwan stock codes."""
        return self.twstock.get_all_stock_codes()

    def get_stock_info(self, code: str) -> StockInfo | None:
        """Get stock information."""
        # Try twstock first
        info = self.twstock.get_stock_info(code)
        if info:
            return info

        # Fallback to yfinance
        yf_info = self.yfinance.get_stock_info(code)
        if yf_info:
            return StockInfo(
                code=code,
                name=yf_info.get("name", ""),
                market="TWSE",
                industry=yf_info.get("industry"),
            )
        return None

    def get_historical_prices(
        self, code: str, start_date: date, end_date: date, source: str = "auto"
    ) -> list[PriceData]:
        """Get historical prices with automatic fallback.
        
        Note: twstock is currently broken due to TWSE API changes,
        so yfinance is used as the primary source for historical data.
        """
        if source == "twstock":
            return self.twstock.get_historical_prices_range(code, start_date, end_date)
        elif source == "yfinance":
            return self.yfinance.get_historical_prices(code, start_date, end_date)
        else:
            # Auto: use yfinance as primary (twstock has API compatibility issues)
            prices = self.yfinance.get_historical_prices(code, start_date, end_date)
            if not prices:
                # Fallback to twstock if yfinance fails
                prices = self.twstock.get_historical_prices_range(code, start_date, end_date)
            return prices

    def get_realtime_price(self, code: str) -> dict[str, Any] | None:
        """Get real-time price (twstock only)."""
        return self.twstock.get_realtime_price(code)

    def get_dividends(self, code: str) -> list[DividendData]:
        """Get dividend history."""
        return self.yfinance.get_dividends(code)

    def get_financials(self, code: str) -> dict[str, Any] | None:
        """Get financial statements."""
        return self.yfinance.get_financials(code)
