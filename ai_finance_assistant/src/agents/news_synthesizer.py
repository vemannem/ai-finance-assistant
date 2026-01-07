import logging
from typing import List

from .base import BaseAgent
from ..core.schemas import AgentInput, AgentOutput, Citation
from ..rag.retriever import RAGRetriever

logger = logging.getLogger(__name__)


class NewsSynthesizerAgent(BaseAgent):
    """Agent for synthesizing financial news and market updates."""
    
    def __init__(self):
        super().__init__(
            name="News Synthesizer Agent",
            description="Synthesizes financial news and provides market context",
            capabilities=[
                "Summarize financial news",
                "Provide market context for events",
                "Explain impact of economic news",
                "Track sector and industry trends",
                "Connect news to investment implications"
            ]
        )
        self.retriever = RAGRetriever()
    
    async def process(self, agent_input: AgentInput) -> AgentOutput:
        """Process news synthesis request."""
        self.tool_calls = []
        
        # Retrieve relevant news/articles from knowledge base
        self._log_tool_call("rag_retrieve", {"query": agent_input.user_message, "category": "news"})
        retrieved_docs = await self.retriever.retrieve(
            query=agent_input.user_message,
            category="news",
            top_k=5
        )
        
        # Also retrieve educational context
        self._log_tool_call("rag_retrieve", {"query": agent_input.user_message, "category": "education"})
        edu_docs = await self.retriever.retrieve(
            query=agent_input.user_message,
            category=None,  # All categories for context
            top_k=3
        )
        
        all_docs = retrieved_docs + edu_docs
        
        # Format citations
        citations = [
            Citation(
                source_url=doc.get("source_url", ""),
                title=doc.get("title", "Unknown"),
                category=doc.get("category", "general"),
                snippet=doc.get("text", "")[:200],
                score=doc.get("score", 0.0)
            )
            for doc in all_docs
        ]
        
        # Build context
        context = self._build_context(all_docs)
        user_context = self._format_user_context(agent_input.user_profile)
        
        messages = [
            {"role": "system", "content": self._get_system_prompt()},
            {"role": "system", "content": f"User Context:\n{user_context}"},
            {"role": "system", "content": f"Retrieved Information:\n{context}"},
            {"role": "user", "content": agent_input.user_message}
        ]
        
        self._log_tool_call("llm_call", {"model": self.model})
        response = await self._call_llm(messages)
        
        return self._create_output(
            answer=response,
            citations=citations,
            confidence=0.8
        )
    
    def _build_context(self, docs: List[dict]) -> str:
        """Build context from retrieved documents."""
        if not docs:
            return "No specific news or articles found. Providing general perspective."
        
        context_parts = []
        for i, doc in enumerate(docs, 1):
            title = doc.get("title", "Unknown")
            text = doc.get("text", "")
            category = doc.get("category", "general")
            date = doc.get("publish_date", "")
            
            context_parts.append(
                f"[{i}] {title}\n"
                f"Category: {category} | Date: {date if date else 'N/A'}\n"
                f"{text[:500]}"
            )
        
        return "\n\n".join(context_parts)
    
    def _get_system_prompt(self) -> str:
        base = super()._get_system_prompt()
        return base + """

When synthesizing news and market information:
1. Provide balanced, objective summaries
2. Explain the potential impact on different investment types
3. Connect news to broader economic themes
4. Distinguish between short-term noise and significant trends
5. Cite your sources using document numbers [1], [2], etc.
6. Avoid making predictions based on news events
7. Help users understand why news matters for their investments"""
