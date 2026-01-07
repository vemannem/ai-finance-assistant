import logging
import math
from typing import Dict, Any, List

from .base import BaseAgent
from ..core.schemas import AgentInput, AgentOutput, RiskAppetite

logger = logging.getLogger(__name__)


class GoalPlanningAgent(BaseAgent):
    """Agent for financial goal planning and projections."""
    
    def __init__(self):
        super().__init__(
            name="Goal Planning Agent",
            description="Helps plan and project financial goals like retirement, college savings, etc.",
            capabilities=[
                "Calculate required savings for goals",
                "Project investment growth",
                "Suggest contribution strategies",
                "Analyze goal feasibility",
                "Provide milestone tracking"
            ]
        )
        
        # Expected annual returns by risk level (simplified assumptions)
        self.return_assumptions = {
            RiskAppetite.CONSERVATIVE: 0.04,  # 4%
            RiskAppetite.MODERATE: 0.07,      # 7%
            RiskAppetite.AGGRESSIVE: 0.10    # 10%
        }
    
    async def process(self, agent_input: AgentInput) -> AgentOutput:
        """Process goal planning request."""
        self.tool_calls = []
        
        # Extract goal parameters
        goal_amount = agent_input.goal_amount
        goal_horizon = agent_input.goal_horizon
        risk_appetite = agent_input.user_profile.risk_appetite if agent_input.user_profile else RiskAppetite.MODERATE
        
        if goal_amount and goal_horizon:
            # Calculate projection
            self._log_tool_call("calculate_projection", {
                "amount": goal_amount,
                "years": goal_horizon,
                "risk": risk_appetite.value
            })
            projection = self._calculate_projection(
                goal_amount, goal_horizon, risk_appetite
            )
            
            messages = [
                {"role": "system", "content": self._get_system_prompt()},
                {"role": "system", "content": f"Projection Data:\n{self._format_projection(projection)}"},
                {"role": "user", "content": agent_input.user_message}
            ]
        else:
            # General goal planning advice
            messages = [
                {"role": "system", "content": self._get_system_prompt()},
                {"role": "user", "content": agent_input.user_message}
            ]
            projection = None
        
        if agent_input.user_profile:
            messages.insert(1, {
                "role": "system",
                "content": f"User Context:\n{self._format_user_context(agent_input.user_profile)}"
            })
        
        self._log_tool_call("llm_call", {"model": self.model})
        response = await self._call_llm(messages)
        
        return self._create_output(
            answer=response,
            structured_data=projection,
            confidence=0.85
        )
    
    def _calculate_projection(
        self,
        target_amount: float,
        years: int,
        risk_appetite: RiskAppetite,
        initial_investment: float = 0.0,
        monthly_contribution: float = 0.0
    ) -> Dict[str, Any]:
        """Calculate financial goal projection."""
        annual_return = self.return_assumptions[risk_appetite]
        monthly_return = annual_return / 12
        months = years * 12
        
        # Calculate monthly contribution needed if not provided
        if monthly_contribution == 0:
            # Using Future Value of Annuity formula, solved for PMT
            if monthly_return > 0:
                fv_initial = initial_investment * ((1 + monthly_return) ** months)
                remaining_target = target_amount - fv_initial
                
                if remaining_target > 0:
                    monthly_contribution_needed = remaining_target * monthly_return / (
                        ((1 + monthly_return) ** months) - 1
                    )
                else:
                    monthly_contribution_needed = 0
            else:
                monthly_contribution_needed = (target_amount - initial_investment) / months if months > 0 else 0
        else:
            monthly_contribution_needed = monthly_contribution
        
        # Calculate projected amount with the contribution
        if monthly_return > 0:
            fv_contributions = monthly_contribution_needed * (
                (((1 + monthly_return) ** months) - 1) / monthly_return
            )
            fv_initial = initial_investment * ((1 + monthly_return) ** months)
            projected_amount = fv_initial + fv_contributions
        else:
            projected_amount = initial_investment + (monthly_contribution_needed * months)
        
        # Calculate milestones
        milestones = self._calculate_milestones(
            initial_investment, monthly_contribution_needed, annual_return, years
        )
        
        # Probability estimation (simplified)
        probability = self._estimate_probability(years, risk_appetite)
        
        return {
            "target_amount": target_amount,
            "projected_amount": round(projected_amount, 2),
            "time_horizon_years": years,
            "monthly_contribution_needed": round(monthly_contribution_needed, 2),
            "projected_return_rate": annual_return * 100,
            "risk_level": risk_appetite.value,
            "probability_of_success": probability,
            "initial_investment": initial_investment,
            "total_contributions": round(monthly_contribution_needed * months, 2),
            "total_investment_growth": round(projected_amount - initial_investment - (monthly_contribution_needed * months), 2),
            "milestones": milestones,
            "assumptions": [
                f"Assumed annual return: {annual_return * 100:.1f}%",
                "Returns are not guaranteed and actual results may vary",
                "Does not account for taxes or inflation",
                "Assumes consistent monthly contributions",
                f"Based on a {risk_appetite.value} investment strategy"
            ]
        }
    
    def _calculate_milestones(
        self,
        initial: float,
        monthly: float,
        annual_return: float,
        years: int
    ) -> List[Dict[str, Any]]:
        """Calculate yearly milestones."""
        milestones = []
        monthly_return = annual_return / 12
        
        for year in range(1, years + 1):
            months = year * 12
            if monthly_return > 0:
                fv_contributions = monthly * ((((1 + monthly_return) ** months) - 1) / monthly_return)
                fv_initial = initial * ((1 + monthly_return) ** months)
                value = fv_initial + fv_contributions
            else:
                value = initial + (monthly * months)
            
            milestones.append({
                "year": year,
                "projected_value": round(value, 2),
                "total_contributed": round(initial + (monthly * months), 2)
            })
        
        return milestones
    
    def _estimate_probability(self, years: int, risk_appetite: RiskAppetite) -> float:
        """Estimate probability of achieving goal (simplified)."""
        # Longer time horizons generally have higher probability of meeting average returns
        base_probability = {
            RiskAppetite.CONSERVATIVE: 0.85,
            RiskAppetite.MODERATE: 0.75,
            RiskAppetite.AGGRESSIVE: 0.65
        }[risk_appetite]
        
        # Time adjustment
        time_bonus = min(0.1, years * 0.005)
        
        return min(0.95, base_probability + time_bonus)
    
    def _format_projection(self, projection: Dict[str, Any]) -> str:
        """Format projection for LLM context."""
        lines = [
            f"Goal Target: ${projection['target_amount']:,.2f}",
            f"Projected Amount: ${projection['projected_amount']:,.2f}",
            f"Time Horizon: {projection['time_horizon_years']} years",
            f"Monthly Contribution Needed: ${projection['monthly_contribution_needed']:,.2f}",
            f"Assumed Annual Return: {projection['projected_return_rate']:.1f}%",
            f"Risk Level: {projection['risk_level'].title()}",
            f"Estimated Success Probability: {projection['probability_of_success'] * 100:.0f}%",
            "",
            "Milestones (selected years):"
        ]
        
        # Show every 5 years or last 5 milestones
        milestones = projection['milestones']
        if len(milestones) > 5:
            display_milestones = [m for m in milestones if m['year'] % 5 == 0 or m['year'] == len(milestones)]
        else:
            display_milestones = milestones
        
        for m in display_milestones:
            lines.append(f"  Year {m['year']}: ${m['projected_value']:,.2f}")
        
        lines.append("\nAssumptions:")
        for assumption in projection['assumptions']:
            lines.append(f"  - {assumption}")
        
        return "\n".join(lines)
    
    def _get_system_prompt(self) -> str:
        base = super()._get_system_prompt()
        return base + """

When helping with goal planning:
1. Explain the calculations and assumptions clearly
2. Discuss the relationship between risk, return, and time horizon
3. Suggest strategies for reaching goals (increasing contributions, adjusting timeline)
4. Be clear about the uncertainty in projections
5. Recommend regular review and adjustment of plans
6. Consider tax-advantaged accounts when relevant (401k, IRA, 529)"""
