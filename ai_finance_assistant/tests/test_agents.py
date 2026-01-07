"""Tests for the specialized agents."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.schemas import AgentInput, UserProfile, RiskAppetite, ExperienceLevel
from src.agents.base import BaseAgent
from src.agents.finance_qa import FinanceQAAgent
from src.agents.goal_planning import GoalPlanningAgent


class TestFinanceQAAgent:
    """Tests for FinanceQAAgent."""
    
    @pytest.fixture
    def agent(self):
        with patch.object(FinanceQAAgent, '__init__', lambda x: None):
            agent = FinanceQAAgent()
            agent.name = "Finance Q&A Agent"
            agent.description = "Test"
            agent.capabilities = []
            agent.tool_calls = []
            agent.model = "gpt-4o"
            return agent
    
    def test_agent_creation(self):
        """Test agent can be instantiated."""
        with patch('src.agents.base.OpenAI'):
            with patch('src.rag.retriever.Pinecone'):
                agent = FinanceQAAgent()
                assert agent.name == "Finance Q&A Agent"
                assert len(agent.capabilities) > 0


class TestGoalPlanningAgent:
    """Tests for GoalPlanningAgent."""
    
    @pytest.fixture
    def agent(self):
        with patch('src.agents.base.OpenAI'):
            return GoalPlanningAgent()
    
    def test_projection_calculation(self, agent):
        """Test goal projection calculations."""
        projection = agent._calculate_projection(
            target_amount=100000,
            years=10,
            risk_appetite=RiskAppetite.MODERATE,
            initial_investment=10000,
            monthly_contribution=500
        )
        
        assert projection["target_amount"] == 100000
        assert projection["time_horizon_years"] == 10
        assert projection["risk_level"] == "moderate"
        assert projection["projected_amount"] > 0
        assert len(projection["milestones"]) == 10
        assert len(projection["assumptions"]) > 0
    
    def test_probability_estimation(self, agent):
        """Test probability estimation."""
        prob_conservative = agent._estimate_probability(10, RiskAppetite.CONSERVATIVE)
        prob_aggressive = agent._estimate_probability(10, RiskAppetite.AGGRESSIVE)
        
        assert prob_conservative > prob_aggressive
        assert 0 < prob_conservative <= 1
        assert 0 < prob_aggressive <= 1


class TestAgentInput:
    """Tests for AgentInput schema."""
    
    def test_minimal_input(self):
        """Test minimal input creation."""
        input_data = AgentInput(user_message="What is a stock?")
        assert input_data.user_message == "What is a stock?"
        assert input_data.user_profile is None
    
    def test_full_input(self):
        """Test full input with all fields."""
        profile = UserProfile(
            risk_appetite=RiskAppetite.AGGRESSIVE,
            time_horizon=20,
            experience_level=ExperienceLevel.ADVANCED
        )
        input_data = AgentInput(
            user_message="Analyze my portfolio",
            user_profile=profile,
            tickers=["AAPL", "GOOGL"]
        )
        assert input_data.user_profile.risk_appetite == RiskAppetite.AGGRESSIVE
        assert len(input_data.tickers) == 2
