import logging
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ..core.config import settings
from ..core.schemas import (
    ChatRequest, ChatResponse, 
    PortfolioHolding, PortfolioAnalysis,
    MarketQuote, MarketHistory, MarketSummary,
    GoalRequest, GoalProjection,
    KnowledgeSearchRequest, KnowledgeSearchResponse,
    AgentStatus, UserProfile, RiskAppetite
)
from ..workflow import FinanceWorkflow
from ..market import MarketDataProvider
from ..rag import RAGRetriever

logger = logging.getLogger(__name__)


# Request/Response models
class PortfolioRequest(BaseModel):
    holdings: List[dict] = Field(..., description="List of portfolio holdings")
    user_profile: Optional[dict] = None


class HealthResponse(BaseModel):
    status: str
    version: str


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    
    app = FastAPI(
        title="AI Finance Assistant API",
        description="Multi-agent financial advisory system with RAG-powered knowledge base",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc"
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"]
    )
    
    # Initialize services
    workflow = FinanceWorkflow()
    market_provider = MarketDataProvider()
    rag_retriever = RAGRetriever()
    
    # Exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}")
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "detail": str(exc)}
        )
    
    # Health check
    @app.get("/api/health", response_model=HealthResponse)
    async def health_check():
        return HealthResponse(status="healthy", version="1.0.0")
    
    # Chat endpoint
    @app.post("/api/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest):
        """Process a chat message through the multi-agent system."""
        try:
            result = await workflow.run(
                message=request.message,
                user_profile=request.user_profile.model_dump() if request.user_profile else None,
                conversation_id=request.conversation_id,
                conversation_history=request.context.get("conversation_history") if request.context else None
            )
            
            return ChatResponse(
                message=result.get("message", ""),
                conversation_id=result.get("conversation_id", ""),
                citations=result.get("citations", []),
                agents_used=result.get("agents_used", []),
                structured_data=result.get("structured_data"),
                disclaimer=settings.disclaimer
            )
        except Exception as e:
            logger.error(f"Chat error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    # Portfolio analysis endpoint
    @app.post("/api/portfolio/analyze")
    async def analyze_portfolio(request: PortfolioRequest):
        """Analyze a portfolio of holdings."""
        try:
            holdings = [
                {
                    "ticker": h.get("ticker", ""),
                    "quantity": h.get("quantity", 0),
                    "cost_basis": h.get("cost_basis")
                }
                for h in request.holdings
            ]
            
            result = await workflow.run(
                message="Analyze my portfolio and provide insights on allocation, diversification, and risk.",
                user_profile=request.user_profile,
                portfolio_holdings=holdings
            )
            
            return {
                "analysis": result.get("structured_data", {}),
                "summary": result.get("message", ""),
                "disclaimer": settings.disclaimer
            }
        except Exception as e:
            logger.error(f"Portfolio analysis error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    # Market quote endpoint
    @app.get("/api/market/quote/{ticker}")
    async def get_quote(ticker: str):
        """Get current quote for a ticker."""
        try:
            quote = await market_provider.get_quote(ticker)
            return quote.model_dump()
        except Exception as e:
            logger.error(f"Quote error for {ticker}: {e}")
            raise HTTPException(status_code=404, detail=f"Could not fetch quote for {ticker}")
    
    # Market history endpoint
    @app.get("/api/market/history/{ticker}")
    async def get_history(ticker: str, period: str = "1mo", interval: str = "1d"):
        """Get historical data for a ticker."""
        try:
            history = await market_provider.get_history(ticker, period, interval)
            return history.model_dump()
        except Exception as e:
            logger.error(f"History error for {ticker}: {e}")
            raise HTTPException(status_code=404, detail=f"Could not fetch history for {ticker}")
    
    # Market summary endpoint
    @app.get("/api/market/summary")
    async def get_market_summary():
        """Get market summary with major indices."""
        try:
            summary = await market_provider.get_market_summary()
            return {
                "indices": [idx.model_dump() for idx in summary.indices],
                "timestamp": summary.timestamp.isoformat()
            }
        except Exception as e:
            logger.error(f"Market summary error: {e}")
            raise HTTPException(status_code=500, detail="Could not fetch market summary")
    
    # Goal projection endpoint
    @app.post("/api/goals/project")
    async def project_goal(request: GoalRequest):
        """Calculate goal projection."""
        try:
            result = await workflow.run(
                message=f"Calculate a projection for my financial goal of ${request.target_amount:,.2f} over {request.time_horizon_years} years.",
                user_profile={
                    "risk_appetite": request.risk_appetite.value,
                    "time_horizon": request.time_horizon_years
                },
                goal_amount=request.target_amount,
                goal_horizon=request.time_horizon_years
            )
            
            return {
                "projection": result.get("structured_data", {}),
                "explanation": result.get("message", ""),
                "disclaimer": settings.disclaimer
            }
        except Exception as e:
            logger.error(f"Goal projection error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    # Knowledge search endpoint
    @app.post("/api/knowledge/search", response_model=KnowledgeSearchResponse)
    async def search_knowledge(request: KnowledgeSearchRequest):
        """Search the knowledge base."""
        try:
            results = await rag_retriever.retrieve(
                query=request.query,
                category=request.category,
                top_k=request.top_k
            )
            
            citations = [
                {
                    "source_url": r.get("source_url", ""),
                    "title": r.get("title", ""),
                    "category": r.get("category", ""),
                    "snippet": r.get("text", "")[:200],
                    "score": r.get("score", 0.0)
                }
                for r in results
            ]
            
            return KnowledgeSearchResponse(
                results=citations,
                query=request.query,
                total_results=len(citations)
            )
        except Exception as e:
            logger.error(f"Knowledge search error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    # Agent status endpoint
    @app.get("/api/agents/status")
    async def get_agent_status():
        """Get status of all agents."""
        return workflow.get_agent_status()
    
    return app
