"""Tests for data models."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from stockagent.data.models import Base, Stock


@pytest.fixture
def session():
    """Create in-memory database session for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestStock:
    """Tests for Stock model."""

    def test_create_stock(self, session):
        """Test creating a stock."""
        stock = Stock(
            code="2330",
            name="台積電",
            market="TWSE",
            industry="半導體",
        )
        session.add(stock)
        session.commit()

        assert stock.id is not None
        assert stock.code == "2330"
        assert stock.name == "台積電"
        assert stock.is_active is True

    def test_stock_repr(self, session):
        """Test stock string representation."""
        stock = Stock(code="2330", name="台積電", market="TWSE")
        assert repr(stock) == "<Stock 2330: 台積電>"

    def test_unique_code(self, session):
        """Test that stock codes must be unique."""
        stock1 = Stock(code="2330", name="台積電", market="TWSE")
        session.add(stock1)
        session.commit()

        stock2 = Stock(code="2330", name="Duplicate", market="TWSE")
        session.add(stock2)

        with pytest.raises(Exception):  # IntegrityError
            session.commit()
