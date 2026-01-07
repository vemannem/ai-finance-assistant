from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from enum import Enum


class RiskAppetite(str, Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class ExperienceLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class UserProfile(BaseModel):
    risk_appetite: RiskAppetite = RiskAppetite.MODERATE
    time_horizon: int = Field(default=10, description="Investment time horizon in years")
    experience_level: ExperienceLevel = ExperienceLevel.BEGINNER
    age: Optional[int] = None
    annual_income: Optional[float] = None
    investment_goals: List[str] = Field(default_factory=list)


class Citation(BaseModel):
    source_url: str
    title: str
    category: str
    snippet: str
    score: float = 0.0


class AgentInput(BaseModel):
    user_message: str
    user_profile: Optional[UserProfile] = None
    conversation_summary: Optional[str] = None
    portfolio_holdings: Optional[List["PortfolioHolding"]] = None
    tickers: Optional[List[str]] = None
    goal_amount: Optional[float] = None
    goal_horizon: Optional[int] = None


class AgentOutput(BaseModel):
    answer_text: str
    structured_data: Optional[Dict[str, Any]] = None
    citations: List[Citation] = Field(default_factory=list)
    tool_calls_made: List[str] = Field(default_factory=list)
    agent_name: str
    confidence: float = 1.0


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    citations: List[Citation] = Field(default_factory=list)


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    user_profile: Optional[UserProfile] = None
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    message: str
    conversation_id: str
    citations: List[Citation] = Field(default_factory=list)
    agents_used: List[str] = Field(default_factory=list)
    structured_data: Optional[Dict[str, Any]] = None
    disclaimer: str


class PortfolioHolding(BaseModel):
    ticker: str
    quantity: float
    cost_basis: Optional[float] = None
    purchase_date: Optional[datetime] = None


class PortfolioAnalysis(BaseModel):
    total_value: float
    total_cost: float
    total_gain_loss: float
    total_gain_loss_pct: float
    holdings: List[Dict[str, Any]]
    allocation: Dict[str, float]
    diversification_score: float
    risk_classification: str
    recommendations: List[str] = Field(default_factory=list)


class MarketQuote(BaseModel):
    ticker: str
    company_name: str
    current_price: float
    change: float
    change_pct: float
    volume: int
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    dividend_yield: Optional[float] = None
    fifty_two_week_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    is_cached: bool = False


class MarketHistory(BaseModel):
    ticker: str
    period: str
    data: List[Dict[str, Any]]
    timestamp: datetime = Field(default_factory=datetime.now)


class MarketSummary(BaseModel):
    indices: List[MarketQuote]
    top_gainers: List[MarketQuote] = Field(default_factory=list)
    top_losers: List[MarketQuote] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)


class GoalRequest(BaseModel):
    target_amount: float
    time_horizon_years: int
    risk_appetite: RiskAppetite = RiskAppetite.MODERATE
    initial_investment: float = 0.0
    monthly_contribution: float = 0.0


class GoalProjection(BaseModel):
    target_amount: float
    projected_amount: float
    time_horizon_years: int
    monthly_contribution_needed: float
    projected_return_rate: float
    risk_level: str
    probability_of_success: float
    milestones: List[Dict[str, Any]] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)


class KnowledgeSearchRequest(BaseModel):
    query: str
    category: Optional[str] = None
    top_k: int = 5


class KnowledgeSearchResponse(BaseModel):
    results: List[Citation]
    query: str
    total_results: int


class AgentStatus(BaseModel):
    name: str
    status: Literal["active", "inactive", "error"]
    description: str
    capabilities: List[str]


AgentInput.model_rebuild()
