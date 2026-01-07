import logging
from typing import List, Dict, Any

from .base import BaseAgent
from ..core.schemas import AgentInput, AgentOutput, PortfolioHolding
from ..market.provider import MarketDataProvider

logger = logging.getLogger(__name__)


class PortfolioAnalysisAgent(BaseAgent):
    """Agent for analyzing investment portfolios."""
    
    def __init__(self):
        super().__init__(
            name="Portfolio Analysis Agent",
            description="Analyzes investment portfolios for diversification, risk, and performance",
            capabilities=[
                "Calculate portfolio total value and performance",
                "Analyze asset allocation and diversification",
                "Assess portfolio risk level",
                "Identify concentration risks",
                "Suggest rebalancing considerations"
            ]
        )
        self.market_provider = MarketDataProvider()
    
    async def process(self, agent_input: AgentInput) -> AgentOutput:
        """Analyze the user's portfolio."""
        self.tool_calls = []
        
        holdings = agent_input.portfolio_holdings or []
        
        if not holdings:
            return self._create_output(
                answer="I don't see any portfolio holdings to analyze. Please provide your holdings with ticker symbols and quantities.",
                structured_data=None,
                confidence=1.0
            )
        
        # Fetch current prices for all holdings
        self._log_tool_call("fetch_quotes", {"tickers": [h.ticker for h in holdings]})
        quotes = await self._fetch_quotes(holdings)
        
        # Calculate portfolio metrics
        analysis = self._analyze_portfolio(holdings, quotes)
        
        # Generate analysis narrative
        user_context = self._format_user_context(agent_input.user_profile)
        
        messages = [
            {"role": "system", "content": self._get_system_prompt()},
            {"role": "system", "content": f"User Context:\n{user_context}"},
            {"role": "system", "content": f"Portfolio Analysis Data:\n{self._format_analysis(analysis)}"},
            {"role": "user", "content": agent_input.user_message}
        ]
        
        self._log_tool_call("llm_call", {"model": self.model})
        response = await self._call_llm(messages)
        
        return self._create_output(
            answer=response,
            structured_data=analysis,
            confidence=0.9
        )
    
    async def _fetch_quotes(self, holdings: List[PortfolioHolding]) -> Dict[str, Any]:
        """Fetch current quotes for all holdings."""
        quotes = {}
        for holding in holdings:
            try:
                quote = await self.market_provider.get_quote(holding.ticker)
                quotes[holding.ticker] = quote
            except Exception as e:
                logger.error(f"Failed to fetch quote for {holding.ticker}: {e}")
                quotes[holding.ticker] = None
        return quotes
    
    def _analyze_portfolio(
        self,
        holdings: List[PortfolioHolding],
        quotes: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform portfolio analysis calculations."""
        holdings_data = []
        total_value = 0.0
        total_cost = 0.0
        
        # Asset class categorization (simplified)
        asset_classes = {
            "stocks": 0.0,
            "etfs": 0.0,
            "bonds": 0.0,
            "other": 0.0
        }
        
        for holding in holdings:
            quote = quotes.get(holding.ticker)
            if quote:
                current_price = quote.current_price
                current_value = current_price * holding.quantity
                cost = (holding.cost_basis or current_price) * holding.quantity
                gain_loss = current_value - cost
                gain_loss_pct = (gain_loss / cost * 100) if cost > 0 else 0
                
                holding_data = {
                    "ticker": holding.ticker,
                    "company_name": quote.company_name,
                    "quantity": holding.quantity,
                    "current_price": current_price,
                    "current_value": current_value,
                    "cost_basis": holding.cost_basis,
                    "total_cost": cost,
                    "gain_loss": gain_loss,
                    "gain_loss_pct": gain_loss_pct
                }
                holdings_data.append(holding_data)
                total_value += current_value
                total_cost += cost
                
                # Categorize asset (simplified logic)
                ticker_upper = holding.ticker.upper()
                if ticker_upper in ["SPY", "QQQ", "VTI", "VOO", "IWM", "VEA", "VWO"]:
                    asset_classes["etfs"] += current_value
                elif ticker_upper in ["BND", "TLT", "AGG", "LQD", "HYG"]:
                    asset_classes["bonds"] += current_value
                else:
                    asset_classes["stocks"] += current_value
        
        # Calculate allocation percentages
        allocation = {}
        for asset_class, value in asset_classes.items():
            if value > 0:
                allocation[asset_class] = round(value / total_value * 100, 2) if total_value > 0 else 0
        
        # Calculate per-holding allocation
        for holding in holdings_data:
            holding["allocation_pct"] = round(
                holding["current_value"] / total_value * 100, 2
            ) if total_value > 0 else 0
        
        # Diversification score (simplified)
        num_holdings = len(holdings_data)
        max_allocation = max(h["allocation_pct"] for h in holdings_data) if holdings_data else 0
        diversification_score = self._calculate_diversification_score(num_holdings, max_allocation)
        
        # Risk classification
        risk_class = self._classify_risk(allocation, holdings_data)
        
        return {
            "total_value": round(total_value, 2),
            "total_cost": round(total_cost, 2),
            "total_gain_loss": round(total_value - total_cost, 2),
            "total_gain_loss_pct": round((total_value - total_cost) / total_cost * 100, 2) if total_cost > 0 else 0,
            "holdings": holdings_data,
            "allocation": allocation,
            "diversification_score": diversification_score,
            "risk_classification": risk_class,
            "num_holdings": num_holdings
        }
    
    def _calculate_diversification_score(self, num_holdings: int, max_allocation: float) -> float:
        """Calculate a simple diversification score (0-100)."""
        # More holdings = better diversification
        holdings_score = min(num_holdings / 20 * 50, 50)  # Max 50 points for holdings
        
        # Lower concentration = better diversification
        concentration_score = max(0, 50 - max_allocation)  # Max 50 points for low concentration
        
        return round(holdings_score + concentration_score, 1)
    
    def _classify_risk(self, allocation: Dict[str, float], holdings: List[dict]) -> str:
        """Classify portfolio risk level."""
        bond_pct = allocation.get("bonds", 0)
        stock_pct = allocation.get("stocks", 0) + allocation.get("etfs", 0)
        
        if bond_pct >= 60:
            return "Conservative"
        elif bond_pct >= 40:
            return "Moderately Conservative"
        elif bond_pct >= 20:
            return "Moderate"
        elif bond_pct >= 10:
            return "Moderately Aggressive"
        else:
            return "Aggressive"
    
    def _format_analysis(self, analysis: Dict[str, Any]) -> str:
        """Format analysis data for LLM context."""
        lines = [
            f"Total Portfolio Value: ${analysis['total_value']:,.2f}",
            f"Total Cost Basis: ${analysis['total_cost']:,.2f}",
            f"Total Gain/Loss: ${analysis['total_gain_loss']:,.2f} ({analysis['total_gain_loss_pct']:.2f}%)",
            f"Number of Holdings: {analysis['num_holdings']}",
            f"Diversification Score: {analysis['diversification_score']}/100",
            f"Risk Classification: {analysis['risk_classification']}",
            "",
            "Asset Allocation:"
        ]
        
        for asset_class, pct in analysis['allocation'].items():
            lines.append(f"  - {asset_class.title()}: {pct}%")
        
        lines.append("\nHoldings:")
        for h in analysis['holdings']:
            lines.append(
                f"  - {h['ticker']}: {h['quantity']} shares @ ${h['current_price']:.2f} = "
                f"${h['current_value']:,.2f} ({h['allocation_pct']}%) | "
                f"G/L: ${h['gain_loss']:,.2f} ({h['gain_loss_pct']:.2f}%)"
            )
        
        return "\n".join(lines)
    
    def _get_system_prompt(self) -> str:
        base = super()._get_system_prompt()
        return base + """

When analyzing portfolios:
1. Explain the key metrics and what they mean
2. Identify strengths and potential concerns
3. Discuss diversification and concentration risks
4. Consider the user's risk appetite and time horizon
5. Suggest general considerations for improvement (not specific buy/sell advice)
6. Be educational about portfolio management concepts"""
