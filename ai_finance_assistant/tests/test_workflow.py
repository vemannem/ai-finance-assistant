"""Tests for the LangGraph workflow."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.workflow.state import WorkflowState
from src.workflow.orchestrator import FinanceWorkflow
from src.core.schemas import UserProfile, RiskAppetite


class TestWorkflowState:
    """Tests for WorkflowState."""
    
    def test_minimal_state(self):
        """Test minimal state creation."""
        state = WorkflowState(user_message="Hello")
        assert state.user_message == "Hello"
        assert state.agents_to_call == []
        assert state.final_response is None
    
    def test_full_state(self):
        """Test full state with all fields."""
        state = WorkflowState(
            user_message="Analyze my portfolio",
            conversation_id="test-123",
            intent="portfolio_analysis",
            agents_to_call=["portfolio_analysis"]
        )
        assert state.conversation_id == "test-123"
        assert len(state.agents_to_call) == 1


class TestFinanceWorkflow:
    """Tests for FinanceWorkflow orchestrator."""
    
    @pytest.fixture
    def workflow(self):
        with patch('src.agents.base.OpenAI'):
            with patch('src.rag.retriever.Pinecone'):
                return FinanceWorkflow()
    
    def test_workflow_creation(self, workflow):
        """Test workflow can be instantiated."""
        assert workflow is not None
        assert len(workflow.agents) == 6
    
    def test_all_agents_registered(self, workflow):
        """Test all 6 agents are registered."""
        expected_agents = [
            "finance_qa",
            "portfolio_analysis",
            "market_analysis",
            "goal_planning",
            "news_synthesizer",
            "tax_education"
        ]
        for agent_name in expected_agents:
            assert agent_name in workflow.agents
    
    def test_extract_tickers(self, workflow):
        """Test ticker extraction from messages."""
        tickers = workflow._extract_tickers("What do you think about AAPL and GOOGL?")
        assert "AAPL" in tickers
        assert "GOOGL" in tickers
    
    def test_extract_tickers_filters_common_words(self, workflow):
        """Test that common words are filtered from tickers."""
        tickers = workflow._extract_tickers("I want to buy AAPL")
        assert "I" not in tickers
        assert "AAPL" in tickers
    
    def test_get_agent_status(self, workflow):
        """Test agent status retrieval."""
        status = workflow.get_agent_status()
        assert len(status) == 6
        for agent_status in status:
            assert "name" in agent_status
            assert "status" in agent_status
            assert "capabilities" in agent_status
