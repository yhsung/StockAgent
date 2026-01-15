"""SQLAlchemy models for Taiwan stock data."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all models."""

    pass


class Stock(Base):
    """Basic stock information."""

    __tablename__ = "stocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(200))
    industry: Mapped[str | None] = mapped_column(String(100))
    market: Mapped[str] = mapped_column(String(20), default="TWSE")  # TWSE or TPEx (OTC)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    listed_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    prices: Mapped[list["PriceHistory"]] = relationship(back_populates="stock", lazy="dynamic")
    financials: Mapped[list["FinancialStatement"]] = relationship(
        back_populates="stock", lazy="dynamic"
    )
    dividends: Mapped[list["Dividend"]] = relationship(back_populates="stock", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Stock {self.code}: {self.name}>"


class PriceHistory(Base):
    """Daily OHLCV price data."""

    __tablename__ = "price_history"
    __table_args__ = (
        UniqueConstraint("stock_id", "date", name="uq_stock_date"),
        Index("ix_price_history_date", "date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int] = mapped_column(Integer, ForeignKey("stocks.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    open: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False)
    turnover: Mapped[int | None] = mapped_column(Integer)  # Trading value in TWD
    transactions: Mapped[int | None] = mapped_column(Integer)  # Number of transactions

    # Relationships
    stock: Mapped["Stock"] = relationship(back_populates="prices")

    def __repr__(self) -> str:
        return f"<PriceHistory {self.stock_id} {self.date}: {self.close}>"


class FinancialStatement(Base):
    """Quarterly/Annual financial statement data."""

    __tablename__ = "financial_statements"
    __table_args__ = (
        UniqueConstraint("stock_id", "year", "quarter", name="uq_stock_year_quarter"),
        Index("ix_financial_year_quarter", "year", "quarter"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int] = mapped_column(Integer, ForeignKey("stocks.id"), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    quarter: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-4, or 0 for annual

    # Income Statement (單位: 千元)
    revenue: Mapped[int | None] = mapped_column(Integer)  # 營業收入
    gross_profit: Mapped[int | None] = mapped_column(Integer)  # 營業毛利
    operating_income: Mapped[int | None] = mapped_column(Integer)  # 營業利益
    net_income: Mapped[int | None] = mapped_column(Integer)  # 本期淨利
    eps: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # 每股盈餘

    # Balance Sheet
    total_assets: Mapped[int | None] = mapped_column(Integer)  # 資產總計
    total_liabilities: Mapped[int | None] = mapped_column(Integer)  # 負債總計
    total_equity: Mapped[int | None] = mapped_column(Integer)  # 權益總計
    shares_outstanding: Mapped[int | None] = mapped_column(Integer)  # 流通在外股數
    book_value_per_share: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # 每股淨值

    # Balance Sheet - Detailed
    current_assets: Mapped[int | None] = mapped_column(Integer)  # 流動資產
    current_liabilities: Mapped[int | None] = mapped_column(Integer)  # 流動負債
    long_term_debt: Mapped[int | None] = mapped_column(Integer)  # 長期負債
    retained_earnings: Mapped[int | None] = mapped_column(Integer)  # 保留盈餘

    # Cash Flow Statement
    operating_cash_flow: Mapped[int | None] = mapped_column(Integer)  # 營業活動現金流
    investing_cash_flow: Mapped[int | None] = mapped_column(Integer)  # 投資活動現金流
    financing_cash_flow: Mapped[int | None] = mapped_column(Integer)  # 籌資活動現金流
    free_cash_flow: Mapped[int | None] = mapped_column(Integer)  # 自由現金流

    # Metadata
    report_date: Mapped[date | None] = mapped_column(Date)  # 財報公布日期
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    stock: Mapped["Stock"] = relationship(back_populates="financials")

    def __repr__(self) -> str:
        return f"<FinancialStatement {self.stock_id} {self.year}Q{self.quarter}>"


class Dividend(Base):
    """Dividend payment history."""

    __tablename__ = "dividends"
    __table_args__ = (
        UniqueConstraint("stock_id", "year", "dividend_type", name="uq_stock_year_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int] = mapped_column(Integer, ForeignKey("stocks.id"), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)  # 股利所屬年度
    dividend_type: Mapped[str] = mapped_column(String(20), default="annual")  # annual, interim

    cash_dividend: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 現金股利
    stock_dividend: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 股票股利
    total_dividend: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 合計股利

    ex_dividend_date: Mapped[date | None] = mapped_column(Date)  # 除息日
    payment_date: Mapped[date | None] = mapped_column(Date)  # 發放日

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    stock: Mapped["Stock"] = relationship(back_populates="dividends")

    def __repr__(self) -> str:
        return f"<Dividend {self.stock_id} {self.year}: {self.total_dividend}>"


class StockMetrics(Base):
    """Calculated metrics snapshot for quick queries."""

    __tablename__ = "stock_metrics"
    __table_args__ = (UniqueConstraint("stock_id", "date", name="uq_metrics_stock_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int] = mapped_column(Integer, ForeignKey("stocks.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    # Valuation Metrics
    pe_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # 本益比
    pb_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # 股價淨值比
    ps_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # 股價營收比
    dividend_yield: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 殖利率

    # Profitability Metrics
    roe: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 股東權益報酬率
    roa: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 資產報酬率
    gross_margin: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 毛利率
    operating_margin: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 營業利益率
    net_margin: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 淨利率

    # Financial Health
    debt_to_equity: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 負債權益比
    current_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # 流動比率
    quick_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # 速動比率

    # Growth Metrics (YoY)
    revenue_growth: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 營收成長率
    earnings_growth: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))  # 盈餘成長率
    peg_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))  # PEG比率

    # Value Score (composite)
    value_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<StockMetrics {self.stock_id} {self.date}: PE={self.pe_ratio}>"


class WatchList(Base):
    """User watchlist for tracking stocks."""

    __tablename__ = "watchlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class WatchListItem(Base):
    """Items in a watchlist."""

    __tablename__ = "watchlist_items"
    __table_args__ = (UniqueConstraint("watchlist_id", "stock_id", name="uq_watchlist_stock"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    watchlist_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("watchlists.id"), nullable=False
    )
    stock_id: Mapped[int] = mapped_column(Integer, ForeignKey("stocks.id"), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    target_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
