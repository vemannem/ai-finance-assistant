from abc import ABC, abstractmethod
from typing import Optional, List
import logging
from openai import OpenAI

from ..core.schemas import AgentInput, AgentOutput, Citation, UserProfile
from ..core.config import settings

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all specialized agents."""
    
    def __init__(self, name: str, description: str, capabilities: List[str]):
        self.name = name
        self.description = description
        self.capabilities = capabilities
        self.tool_calls: List[str] = []
        
        # Use Replit AI Integrations for LLM if available, otherwise use direct OpenAI
        if settings.ai_integrations_openai_api_key and settings.ai_integrations_openai_base_url:
            self.llm_client = OpenAI(
                api_key=settings.ai_integrations_openai_api_key,
                base_url=settings.ai_integrations_openai_base_url
            )
            self.model = "gpt-4o"
        else:
            self.llm_client = OpenAI(api_key=settings.openai_api_key)
            self.model = settings.llm_model
    
    @abstractmethod
    async def process(self, agent_input: AgentInput) -> AgentOutput:
        """Process the input and return agent output."""
        pass
    
    def _log_tool_call(self, tool_name: str, params: dict = None):
        """Log a tool call for transparency."""
        call_str = f"{tool_name}"
        if params:
            call_str += f"({params})"
        self.tool_calls.append(call_str)
        logger.info(f"Agent {self.name} called tool: {call_str}")
    
    def _create_output(
        self,
        answer: str,
        structured_data: dict = None,
        citations: List[Citation] = None,
        confidence: float = 1.0
    ) -> AgentOutput:
        """Create standardized agent output."""
        return AgentOutput(
            answer_text=answer,
            structured_data=structured_data,
            citations=citations or [],
            tool_calls_made=self.tool_calls.copy(),
            agent_name=self.name,
            confidence=confidence
        )
    
    def _get_system_prompt(self) -> str:
        """Get the base system prompt for the agent."""
        return f"""You are {self.name}, a specialized financial AI assistant.

Your capabilities include: {', '.join(self.capabilities)}

Guidelines:
- Provide accurate, helpful financial information
- Always include educational context
- Never provide specific buy/sell recommendations
- Cite sources when using retrieved information
- Be clear about limitations and uncertainties
- Include risk considerations where appropriate

{settings.disclaimer}"""
    
    async def _call_llm(
        self,
        messages: List[dict],
        temperature: float = None,
        max_tokens: int = None
    ) -> str:
        """Call the LLM with the given messages."""
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or settings.llm_temperature,
                max_tokens=max_tokens or settings.llm_max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise
    
    def _format_user_context(self, user_profile: Optional[UserProfile]) -> str:
        """Format user profile for context."""
        if not user_profile:
            return "No user profile provided."
        
        context_parts = [
            f"Risk Appetite: {user_profile.risk_appetite.value}",
            f"Investment Time Horizon: {user_profile.time_horizon} years",
            f"Experience Level: {user_profile.experience_level.value}"
        ]
        
        if user_profile.age:
            context_parts.append(f"Age: {user_profile.age}")
        if user_profile.investment_goals:
            context_parts.append(f"Goals: {', '.join(user_profile.investment_goals)}")
        
        return "\n".join(context_parts)
