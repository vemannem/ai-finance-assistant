import logging
from typing import List, Dict, Any

from .base import BaseAgent
from ..core.schemas import AgentInput, AgentOutput
from ..market.provider import MarketDataProvider

logger = logging.getLogger(__name__)


class MarketAnalysisAgent(BaseAgent):
    """Agent for market data analysis and trends."""
    
    def __init__(self):
        super().__init__(
            name="Market Analysis Agent",
            description="Analyzes market data, stock quotes, and market trends",
            capabilities=[
                "Fetch and explain stock quotes",
                "Analyze price history and trends",
                "Provide market overview and indices",
                "Compare multiple securities",
                "Explain market movements"
            ]
        )
        self.market_provider = MarketDataProvider()
    
    async def process(self, agent_input: AgentInput) -> AgentOutput:
        """Process market analysis request."""
        self.tool_calls = []
        
        tickers = agent_input.tickers or self._extract_tickers(agent_input.user_message)
        
        if not tickers:
            # Provide general market overview
            return await self._provide_market_overview(agent_input)
        
        # Fetch data for requested tickers
        market_data = await self._fetch_market_data(tickers)
        
        # Generate analysis
        user_context = self._format_user_context(agent_input.user_profile)
        
        messages = [
            {"role": "system", "content": self._get_system_prompt()},
            {"role": "system", "content": f"User Context:\n{user_context}"},
            {"role": "system", "content": f"Market Data:\n{self._format_market_data(market_data)}"},
            {"role": "user", "content": agent_input.user_message}
        ]
        
        self._log_tool_call("llm_call", {"model": self.model})
        response = await self._call_llm(messages)
        
        return self._create_output(
            answer=response,
            structured_data=market_data,
            confidence=0.9
        )
    
    async def _provide_market_overview(self, agent_input: AgentInput) -> AgentOutput:
        """Provide general market overview."""
        self._log_tool_call("get_market_summary")
        
        try:
            summary = await self.market_provider.get_market_summary()
            
            messages = [
                {"role": "system", "content": self._get_system_prompt()},
                {"role": "system", "content": f"Market Summary:\n{self._format_summary(summary)}"},
                {"role": "user", "content": agent_input.user_message}
            ]
            
            self._log_tool_call("llm_call", {"model": self.model})
            response = await self._call_llm(messages)
            
            return self._create_output(
                answer=response,
                structured_data={"market_summary": summary},
                confidence=0.85
            )
        except Exception as e:
            logger.error(f"Failed to get market summary: {e}")
            return self._create_output(
                answer="I'm having trouble fetching market data right now. Please try again in a moment.",
                confidence=0.5
            )
    
    async def _fetch_market_data(self, tickers: List[str]) -> Dict[str, Any]:
        """Fetch market data for tickers."""
        data = {"quotes": [], "history": {}}
        
        for ticker in tickers[:5]:  # Limit to 5 tickers
            try:
                self._log_tool_call("get_quote", {"ticker": ticker})
                quote = await self.market_provider.get_quote(ticker)
                data["quotes"].append({
                    "ticker": quote.ticker,
                    "company_name": quote.company_name,
                    "current_price": quote.current_price,
                    "change": quote.change,
                    "change_pct": quote.change_pct,
                    "volume": quote.volume,
                    "market_cap": quote.market_cap,
                    "pe_ratio": quote.pe_ratio,
                    "fifty_two_week_high": quote.fifty_two_week_high,
                    "fifty_two_week_low": quote.fifty_two_week_low
                })
                
                # Get recent history
                self._log_tool_call("get_history", {"ticker": ticker, "period": "1mo"})
                history = await self.market_provider.get_history(ticker, period="1mo")
                data["history"][ticker] = history.data[-5:] if history.data else []
                
            except Exception as e:
                logger.error(f"Failed to fetch data for {ticker}: {e}")
                data["quotes"].append({"ticker": ticker, "error": str(e)})
        
        return data
    
    def _extract_tickers(self, message: str) -> List[str]:
        """Extract potential ticker symbols from message."""
        import re
        # Look for common ticker patterns (1-5 uppercase letters)
        pattern = r'\b([A-Z]{1,5})\b'
        matches = re.findall(pattern, message.upper())
        
        # Filter out common words
        common_words = {"I", "A", "AN", "THE", "AND", "OR", "IS", "IT", "TO", "IN", "ON", "AT", "FOR", "OF", "MY", "ME"}
        tickers = [m for m in matches if m not in common_words]
        
        return tickers[:5]  # Return max 5
    
    def _format_market_data(self, data: Dict[str, Any]) -> str:
        """Format market data for LLM context."""
        lines = []
        
        for quote in data.get("quotes", []):
            if "error" in quote:
                lines.append(f"{quote['ticker']}: Error fetching data")
            else:
                change_symbol = "+" if quote.get("change", 0) >= 0 else ""
                lines.append(
                    f"{quote['ticker']} ({quote.get('company_name', 'N/A')}):\n"
                    f"  Price: ${quote.get('current_price', 0):.2f}\n"
                    f"  Change: {change_symbol}${quote.get('change', 0):.2f} ({change_symbol}{quote.get('change_pct', 0):.2f}%)\n"
                    f"  Volume: {quote.get('volume', 0):,}\n"
                    f"  Market Cap: ${quote.get('market_cap', 0):,.0f}\n"
                    f"  P/E Ratio: {quote.get('pe_ratio', 'N/A')}\n"
                    f"  52-Week Range: ${quote.get('fifty_two_week_low', 0):.2f} - ${quote.get('fifty_two_week_high', 0):.2f}"
                )
        
        return "\n\n".join(lines)
    
    def _format_summary(self, summary: Dict[str, Any]) -> str:
        """Format market summary for LLM context."""
        lines = ["Major Indices:"]
        
        for index in summary.get("indices", []):
            change_symbol = "+" if index.get("change", 0) >= 0 else ""
            lines.append(
                f"  {index.get('ticker', 'N/A')}: ${index.get('current_price', 0):,.2f} "
                f"({change_symbol}{index.get('change_pct', 0):.2f}%)"
            )
        
        return "\n".join(lines)
    
    def _get_system_prompt(self) -> str:
        base = super()._get_system_prompt()
        return base + """

When analyzing market data:
1. Explain what the numbers mean in plain terms
2. Put movements in context (daily, weekly, historical)
3. Discuss relevant factors that might influence prices
4. Compare to benchmarks when appropriate
5. Avoid predicting future price movements
6. Educate about market concepts when relevant"""
