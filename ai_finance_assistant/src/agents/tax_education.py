import logging
from typing import List

from .base import BaseAgent
from ..core.schemas import AgentInput, AgentOutput, Citation
from ..rag.retriever import RAGRetriever

logger = logging.getLogger(__name__)


class TaxEducationAgent(BaseAgent):
    """Agent for tax-related education and information."""
    
    def __init__(self):
        super().__init__(
            name="Tax Education Agent",
            description="Provides educational information about investment taxes and tax-efficient strategies",
            capabilities=[
                "Explain capital gains taxes",
                "Discuss tax-advantaged accounts",
                "Explain tax-loss harvesting concepts",
                "Discuss dividend taxation",
                "Provide general tax planning education"
            ]
        )
        self.retriever = RAGRetriever()
    
    async def process(self, agent_input: AgentInput) -> AgentOutput:
        """Process tax education request."""
        self.tool_calls = []
        
        # Retrieve tax-related content
        self._log_tool_call("rag_retrieve", {"query": agent_input.user_message, "category": "taxes"})
        retrieved_docs = await self.retriever.retrieve(
            query=agent_input.user_message,
            category="taxes",
            top_k=5
        )
        
        # Format citations
        citations = [
            Citation(
                source_url=doc.get("source_url", ""),
                title=doc.get("title", "Unknown"),
                category=doc.get("category", "taxes"),
                snippet=doc.get("text", "")[:200],
                score=doc.get("score", 0.0)
            )
            for doc in retrieved_docs
        ]
        
        # Build context
        context = self._build_context(retrieved_docs)
        user_context = self._format_user_context(agent_input.user_profile)
        
        messages = [
            {"role": "system", "content": self._get_system_prompt()},
            {"role": "system", "content": f"User Context:\n{user_context}"},
            {"role": "system", "content": f"Tax Education Resources:\n{context}"},
            {"role": "user", "content": agent_input.user_message}
        ]
        
        self._log_tool_call("llm_call", {"model": self.model})
        response = await self._call_llm(messages)
        
        return self._create_output(
            answer=response,
            citations=citations,
            confidence=0.85
        )
    
    def _build_context(self, docs: List[dict]) -> str:
        """Build context from retrieved tax documents."""
        if not docs:
            return "No specific tax documents found. Providing general tax education."
        
        context_parts = []
        for i, doc in enumerate(docs, 1):
            title = doc.get("title", "Unknown")
            text = doc.get("text", "")
            context_parts.append(f"[{i}] {title}:\n{text}")
        
        return "\n\n".join(context_parts)
    
    def _get_system_prompt(self) -> str:
        base = super()._get_system_prompt()
        return base + """

IMPORTANT: You are providing general tax education, NOT tax advice.

When discussing tax topics:
1. Explain tax concepts in simple, understandable terms
2. Always recommend consulting a qualified tax professional for specific situations
3. Discuss the general principles rather than specific tax strategies
4. Explain the difference between short-term and long-term capital gains
5. Discuss tax-advantaged accounts (401k, IRA, Roth, 529, HSA)
6. Explain concepts like tax-loss harvesting at a high level
7. Cite sources when using retrieved information
8. Be clear about what varies by state/jurisdiction

Always include a reminder that tax laws change and personal situations vary, 
so professional advice is essential for actual tax decisions."""
