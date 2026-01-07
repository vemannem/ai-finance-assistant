"""Tests for market data provider."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.market.provider import MarketDataProvider
from src.core.schemas import MarketQuote


class TestMarketDataProvider:
    """Tests for MarketDataProvider."""
    
    @pytest.fixture
    def provider(self):
        return MarketDataProvider()
    
    def test_provider_creation(self, provider):
        """Test provider can be instantiated."""
        assert provider is not None
        assert len(provider.major_indices) == 3
    
    def test_cache_initialization(self, provider):
        """Test caches are initialized."""
        assert provider.quote_cache is not None
        assert provider.history_cache is not None
        assert provider.summary_cache is not None
    
    @pytest.mark.asyncio
    async def test_get_quote_with_mock(self, provider):
        """Test get_quote with mocked yfinance."""
        mock_info = {
            "shortName": "Apple Inc.",
            "regularMarketPrice": 150.0,
            "regularMarketPreviousClose": 148.0,
            "regularMarketVolume": 50000000,
            "marketCap": 2500000000000,
            "trailingPE": 25.0,
            "fiftyTwoWeekHigh": 180.0,
            "fiftyTwoWeekLow": 120.0
        }
        
        with patch('yfinance.Ticker') as mock_ticker:
            mock_ticker.return_value.info = mock_info
            quote = await provider.get_quote("AAPL")
            
            assert quote.ticker == "AAPL"
            assert quote.company_name == "Apple Inc."
            assert quote.current_price == 150.0
            assert quote.change == 2.0


class TestMarketQuote:
    """Tests for MarketQuote schema."""
    
    def test_quote_creation(self):
        """Test MarketQuote creation."""
        quote = MarketQuote(
            ticker="AAPL",
            company_name="Apple Inc.",
            current_price=150.0,
            change=2.0,
            change_pct=1.35,
            volume=50000000
        )
        
        assert quote.ticker == "AAPL"
        assert quote.current_price == 150.0
        assert quote.is_cached == False
