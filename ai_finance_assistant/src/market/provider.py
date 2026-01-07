import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod
import yfinance as yf
from cachetools import TTLCache
from tenacity import retry, stop_after_attempt, wait_exponential

from ..core.schemas import MarketQuote, MarketHistory, MarketSummary
from ..core.config import settings

logger = logging.getLogger(__name__)


class BaseMarketDataProvider(ABC):
    """Abstract base class for market data providers."""
    
    @abstractmethod
    async def get_quote(self, ticker: str) -> MarketQuote:
        """Get current quote for a ticker."""
        pass
    
    @abstractmethod
    async def get_history(self, ticker: str, period: str = "1mo") -> MarketHistory:
        """Get historical data for a ticker."""
        pass
    
    @abstractmethod
    async def get_market_summary(self) -> MarketSummary:
        """Get market summary with major indices."""
        pass


class MarketDataProvider(BaseMarketDataProvider):
    """Market data provider using yFinance with caching."""
    
    def __init__(self):
        self.quote_cache = TTLCache(maxsize=1000, ttl=settings.market_cache_ttl)
        self.history_cache = TTLCache(maxsize=500, ttl=settings.market_cache_ttl * 2)
        self.summary_cache = TTLCache(maxsize=1, ttl=60)  # 1 minute for summary
        
        # Major indices for market summary
        self.major_indices = ["^GSPC", "^DJI", "^IXIC"]  # S&P 500, Dow Jones, Nasdaq
        self.index_names = {
            "^GSPC": "S&P 500",
            "^DJI": "Dow Jones",
            "^IXIC": "Nasdaq"
        }
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def get_quote(self, ticker: str) -> MarketQuote:
        """Get current quote for a ticker with caching."""
        ticker = ticker.upper().strip()
        cache_key = f"quote_{ticker}"
        
        # Check cache
        if cache_key in self.quote_cache:
            cached = self.quote_cache[cache_key]
            cached.is_cached = True
            return cached
        
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            # Get current price - try multiple fields
            current_price = info.get("regularMarketPrice") or info.get("currentPrice") or info.get("previousClose", 0)
            previous_close = info.get("regularMarketPreviousClose") or info.get("previousClose", current_price)
            
            change = current_price - previous_close
            change_pct = (change / previous_close * 100) if previous_close > 0 else 0
            
            quote = MarketQuote(
                ticker=ticker,
                company_name=info.get("shortName") or info.get("longName", ticker),
                current_price=current_price,
                change=round(change, 2),
                change_pct=round(change_pct, 2),
                volume=info.get("regularMarketVolume") or info.get("volume", 0),
                market_cap=info.get("marketCap"),
                pe_ratio=info.get("trailingPE") or info.get("forwardPE"),
                dividend_yield=info.get("dividendYield"),
                fifty_two_week_high=info.get("fiftyTwoWeekHigh"),
                fifty_two_week_low=info.get("fiftyTwoWeekLow"),
                is_cached=False
            )
            
            # Cache the result
            self.quote_cache[cache_key] = quote
            return quote
            
        except Exception as e:
            logger.error(f"Failed to fetch quote for {ticker}: {e}")
            
            # Return cached data if available (even if expired)
            if cache_key in self.quote_cache:
                cached = self.quote_cache[cache_key]
                cached.is_cached = True
                logger.info(f"Returning stale cached data for {ticker}")
                return cached
            
            raise
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def get_history(
        self,
        ticker: str,
        period: str = "1mo",
        interval: str = "1d"
    ) -> MarketHistory:
        """Get historical data for a ticker."""
        ticker = ticker.upper().strip()
        cache_key = f"history_{ticker}_{period}_{interval}"
        
        # Check cache
        if cache_key in self.history_cache:
            return self.history_cache[cache_key]
        
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=period, interval=interval)
            
            data = []
            for date, row in hist.iterrows():
                data.append({
                    "date": date.strftime("%Y-%m-%d"),
                    "open": round(row["Open"], 2),
                    "high": round(row["High"], 2),
                    "low": round(row["Low"], 2),
                    "close": round(row["Close"], 2),
                    "volume": int(row["Volume"])
                })
            
            history = MarketHistory(
                ticker=ticker,
                period=period,
                data=data
            )
            
            self.history_cache[cache_key] = history
            return history
            
        except Exception as e:
            logger.error(f"Failed to fetch history for {ticker}: {e}")
            raise
    
    async def get_market_summary(self) -> MarketSummary:
        """Get market summary with major indices."""
        cache_key = "market_summary"
        
        if cache_key in self.summary_cache:
            return self.summary_cache[cache_key]
        
        indices = []
        for index_ticker in self.major_indices:
            try:
                quote = await self.get_quote(index_ticker)
                quote.company_name = self.index_names.get(index_ticker, quote.company_name)
                indices.append(quote)
            except Exception as e:
                logger.error(f"Failed to fetch index {index_ticker}: {e}")
        
        summary = MarketSummary(indices=indices)
        self.summary_cache[cache_key] = summary
        return summary
    
    def clear_cache(self):
        """Clear all caches."""
        self.quote_cache.clear()
        self.history_cache.clear()
        self.summary_cache.clear()
        logger.info("Market data cache cleared")
