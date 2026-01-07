import logging
from typing import Dict, Any, List, Optional
import uuid
from langgraph.graph import StateGraph, END
from openai import OpenAI

from .state import WorkflowState
from ..core.config import settings
from ..core.schemas import AgentInput, AgentOutput, Citation
from ..agents import (
    FinanceQAAgent,
    PortfolioAnalysisAgent,
    MarketAnalysisAgent,
    GoalPlanningAgent,
    NewsSynthesizerAgent,
    TaxEducationAgent
)

logger = logging.getLogger(__name__)


class FinanceWorkflow:
    """LangGraph-based workflow orchestrator for the multi-agent system."""
    
    def __init__(self):
        # Initialize agents
        self.agents = {
            "finance_qa": FinanceQAAgent(),
            "portfolio_analysis": PortfolioAnalysisAgent(),
            "market_analysis": MarketAnalysisAgent(),
            "goal_planning": GoalPlanningAgent(),
            "news_synthesizer": NewsSynthesizerAgent(),
            "tax_education": TaxEducationAgent()
        }
        
        # LLM for routing
        if settings.ai_integrations_openai_api_key and settings.ai_integrations_openai_base_url:
            self.router_client = OpenAI(
                api_key=settings.ai_integrations_openai_api_key,
                base_url=settings.ai_integrations_openai_base_url
            )
            self.router_model = "gpt-4o"
        else:
            self.router_client = OpenAI(api_key=settings.openai_api_key)
            self.router_model = settings.llm_model
        
        # Build the workflow graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state graph."""
        workflow = StateGraph(WorkflowState)
        
        # Add nodes
        workflow.add_node("normalize_input", self._normalize_input)
        workflow.add_node("route_intent", self._route_intent)
        workflow.add_node("execute_agents", self._execute_agents)
        workflow.add_node("synthesize_response", self._synthesize_response)
        
        # Define edges
        workflow.set_entry_point("normalize_input")
        workflow.add_edge("normalize_input", "route_intent")
        workflow.add_edge("route_intent", "execute_agents")
        workflow.add_edge("execute_agents", "synthesize_response")
        workflow.add_edge("synthesize_response", END)
        
        return workflow.compile()
    
    async def _normalize_input(self, state: WorkflowState) -> Dict[str, Any]:
        """Normalize and validate input."""
        logger.info(f"Normalizing input: {state.user_message[:50]}...")
        
        # Generate conversation ID if not provided
        if not state.conversation_id:
            state.conversation_id = str(uuid.uuid4())
        
        # Extract tickers from message if not provided
        if not state.tickers:
            state.tickers = self._extract_tickers(state.user_message)
        
        return {"conversation_id": state.conversation_id, "tickers": state.tickers}
    
    async def _route_intent(self, state: WorkflowState) -> Dict[str, Any]:
        """Route the request to appropriate agent(s)."""
        logger.info("Routing intent...")
        
        routing_prompt = f"""Analyze this user message and determine which financial assistant agent(s) should handle it.

Available agents:
1. finance_qa - General financial questions, investing basics, terminology
2. portfolio_analysis - Analyze holdings, allocation, diversification, performance
3. market_analysis - Stock quotes, market data, price history, trends
4. goal_planning - Financial goal calculations, retirement planning, projections
5. news_synthesizer - Financial news, market events, economic updates
6. tax_education - Tax concepts, tax-advantaged accounts, capital gains

User message: {state.user_message}

Context:
- Has portfolio data: {bool(state.portfolio_holdings)}
- Has specific tickers: {bool(state.tickers)}
- Has goal amount: {bool(state.goal_amount)}

Respond with a JSON object containing:
- "intent": Brief description of user's intent
- "agents": List of agent names to call (1-3 agents, in order of priority)

Example response:
{{"intent": "portfolio performance analysis", "agents": ["portfolio_analysis"]}}
{{"intent": "retirement goal with portfolio context", "agents": ["goal_planning", "portfolio_analysis"]}}
"""
        
        try:
            response = self.router_client.chat.completions.create(
                model=self.router_model,
                messages=[{"role": "user", "content": routing_prompt}],
                response_format={"type": "json_object"},
                max_tokens=200
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            
            intent = result.get("intent", "general inquiry")
            agents = result.get("agents", ["finance_qa"])
            
            # Validate agent names
            valid_agents = [a for a in agents if a in self.agents]
            if not valid_agents:
                valid_agents = ["finance_qa"]
            
            logger.info(f"Routed to agents: {valid_agents}")
            return {"intent": intent, "agents_to_call": valid_agents}
            
        except Exception as e:
            logger.error(f"Routing failed: {e}")
            return {"intent": "general inquiry", "agents_to_call": ["finance_qa"]}
    
    async def _execute_agents(self, state: WorkflowState) -> Dict[str, Any]:
        """Execute the selected agent(s)."""
        agent_outputs = {}
        all_citations = []
        all_tool_calls = []
        
        for agent_name in state.agents_to_call:
            logger.info(f"Executing agent: {agent_name}")
            
            agent = self.agents.get(agent_name)
            if not agent:
                continue
            
            # Build agent input
            agent_input = AgentInput(
                user_message=state.user_message,
                user_profile=state.user_profile,
                conversation_summary=self._get_conversation_summary(state.conversation_history),
                portfolio_holdings=state.portfolio_holdings,
                tickers=state.tickers,
                goal_amount=state.goal_amount,
                goal_horizon=state.goal_horizon
            )
            
            try:
                output: AgentOutput = await agent.process(agent_input)
                agent_outputs[agent_name] = {
                    "answer": output.answer_text,
                    "structured_data": output.structured_data,
                    "citations": [c.model_dump() for c in output.citations],
                    "confidence": output.confidence
                }
                all_citations.extend(output.citations)
                all_tool_calls.extend(output.tool_calls_made)
                
            except Exception as e:
                logger.error(f"Agent {agent_name} failed: {e}")
                agent_outputs[agent_name] = {
                    "answer": f"I encountered an issue processing your request with {agent_name}.",
                    "error": str(e)
                }
        
        return {
            "agent_outputs": agent_outputs,
            "citations": all_citations,
            "tool_calls": all_tool_calls
        }
    
    async def _synthesize_response(self, state: WorkflowState) -> Dict[str, Any]:
        """Synthesize final response from agent outputs."""
        logger.info("Synthesizing response...")
        
        if len(state.agent_outputs) == 1:
            # Single agent - use its response directly
            agent_name = list(state.agent_outputs.keys())[0]
            output = state.agent_outputs[agent_name]
            final_response = output.get("answer", "")
            structured_data = output.get("structured_data")
        else:
            # Multiple agents - synthesize responses
            synthesis_prompt = f"""Synthesize these agent responses into a coherent answer.

User question: {state.user_message}

Agent responses:
"""
            for agent_name, output in state.agent_outputs.items():
                synthesis_prompt += f"\n{agent_name}:\n{output.get('answer', '')}\n"
            
            synthesis_prompt += """
Create a unified response that:
1. Combines insights from all agents coherently
2. Avoids repetition
3. Maintains clear structure
4. Preserves citations (reference by number)
5. Ends with the educational disclaimer
"""
            
            try:
                response = self.router_client.chat.completions.create(
                    model=self.router_model,
                    messages=[{"role": "user", "content": synthesis_prompt}],
                    max_tokens=2000
                )
                final_response = response.choices[0].message.content
            except Exception as e:
                logger.error(f"Synthesis failed: {e}")
                # Fallback: concatenate responses
                final_response = "\n\n".join(
                    output.get("answer", "") for output in state.agent_outputs.values()
                )
            
            # Merge structured data
            structured_data = {}
            for output in state.agent_outputs.values():
                if output.get("structured_data"):
                    structured_data.update(output["structured_data"])
        
        # Add disclaimer if not present
        if "DISCLAIMER" not in final_response.upper():
            final_response += f"\n\n---\n{settings.disclaimer}"
        
        return {
            "final_response": final_response,
            "structured_data": structured_data
        }
    
    def _extract_tickers(self, message: str) -> List[str]:
        """Extract potential ticker symbols from message."""
        import re
        pattern = r'\b([A-Z]{1,5})\b'
        matches = re.findall(pattern, message.upper())
        common_words = {"I", "A", "AN", "THE", "AND", "OR", "IS", "IT", "TO", "IN", "ON", "AT", "FOR", "OF", "MY", "ME", "DO", "IF", "SO", "AS", "UP"}
        return [m for m in matches if m not in common_words][:5]
    
    def _get_conversation_summary(self, history: List[Dict[str, str]]) -> Optional[str]:
        """Get summary of recent conversation history."""
        if not history:
            return None
        
        # Take last 5 exchanges
        recent = history[-10:]
        summary_parts = []
        for msg in recent:
            role = msg.get("role", "user")
            content = msg.get("content", "")[:200]
            summary_parts.append(f"{role}: {content}")
        
        return "\n".join(summary_parts)
    
    async def run(
        self,
        message: str,
        user_profile: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        portfolio_holdings: Optional[List[Dict[str, Any]]] = None,
        goal_amount: Optional[float] = None,
        goal_horizon: Optional[int] = None
    ) -> Dict[str, Any]:
        """Run the workflow with the given input."""
        from ..core.schemas import UserProfile, PortfolioHolding, RiskAppetite, ExperienceLevel
        
        # Convert user profile
        profile = None
        if user_profile:
            profile = UserProfile(
                risk_appetite=RiskAppetite(user_profile.get("risk_appetite", "moderate")),
                time_horizon=user_profile.get("time_horizon", 10),
                experience_level=ExperienceLevel(user_profile.get("experience_level", "beginner")),
                age=user_profile.get("age"),
                investment_goals=user_profile.get("investment_goals", [])
            )
        
        # Convert portfolio holdings
        holdings = None
        if portfolio_holdings:
            holdings = [
                PortfolioHolding(
                    ticker=h.get("ticker", ""),
                    quantity=h.get("quantity", 0),
                    cost_basis=h.get("cost_basis")
                )
                for h in portfolio_holdings
            ]
        
        # Create initial state
        initial_state = WorkflowState(
            user_message=message,
            user_profile=profile,
            conversation_id=conversation_id,
            conversation_history=conversation_history or [],
            portfolio_holdings=holdings,
            goal_amount=goal_amount,
            goal_horizon=goal_horizon
        )
        
        # Run the graph
        try:
            result = await self.graph.ainvoke(initial_state)
            
            return {
                "message": result.get("final_response", ""),
                "conversation_id": result.get("conversation_id", ""),
                "citations": [c.model_dump() if hasattr(c, 'model_dump') else c for c in result.get("citations", [])],
                "agents_used": result.get("agents_to_call", []),
                "structured_data": result.get("structured_data"),
                "disclaimer": settings.disclaimer
            }
        except Exception as e:
            logger.error(f"Workflow failed: {e}")
            return {
                "message": f"I apologize, but I encountered an error processing your request. Please try again.\n\n{settings.disclaimer}",
                "conversation_id": conversation_id or str(uuid.uuid4()),
                "error": str(e),
                "disclaimer": settings.disclaimer
            }
    
    def get_agent_status(self) -> List[Dict[str, Any]]:
        """Get status of all agents."""
        return [
            {
                "name": agent.name,
                "status": "active",
                "description": agent.description,
                "capabilities": agent.capabilities
            }
            for agent in self.agents.values()
        ]
