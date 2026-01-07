from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime

from ..core.schemas import UserProfile, Citation, PortfolioHolding


class WorkflowState(BaseModel):
    """State schema for LangGraph workflow."""
    
    # Input
    user_message: str
    user_profile: Optional[UserProfile] = None
    conversation_id: Optional[str] = None
    conversation_history: List[Dict[str, str]] = Field(default_factory=list)
    
    # Context
    portfolio_holdings: Optional[List[PortfolioHolding]] = None
    tickers: Optional[List[str]] = None
    goal_amount: Optional[float] = None
    goal_horizon: Optional[int] = None
    
    # Routing
    intent: Optional[str] = None
    agents_to_call: List[str] = Field(default_factory=list)
    current_agent: Optional[str] = None
    
    # Agent outputs
    agent_outputs: Dict[str, Any] = Field(default_factory=dict)
    
    # Response synthesis
    final_response: Optional[str] = None
    citations: List[Citation] = Field(default_factory=list)
    structured_data: Optional[Dict[str, Any]] = None
    
    # Metadata
    timestamp: datetime = Field(default_factory=datetime.now)
    error: Optional[str] = None
    tool_calls: List[str] = Field(default_factory=list)
    
    class Config:
        arbitrary_types_allowed = True
