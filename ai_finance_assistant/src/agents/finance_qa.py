import logging
from typing import List

from .base import BaseAgent
from ..core.schemas import AgentInput, AgentOutput, Citation
from ..rag.retriever import RAGRetriever

logger = logging.getLogger(__name__)


class FinanceQAAgent(BaseAgent):
    """Agent for general financial Q&A using RAG."""
    
    def __init__(self):
        super().__init__(
            name="Finance Q&A Agent",
            description="Answers general financial questions using a curated knowledge base",
            capabilities=[
                "Answer questions about investing basics",
                "Explain financial concepts and terminology",
                "Provide educational information about stocks, bonds, ETFs",
                "Discuss retirement planning concepts",
                "Explain budgeting and saving strategies"
            ]
        )
        self.retriever = RAGRetriever()
    
    async def process(self, agent_input: AgentInput) -> AgentOutput:
        """Process a financial question using RAG."""
        self.tool_calls = []
        
        # Retrieve relevant documents
        self._log_tool_call("rag_retrieve", {"query": agent_input.user_message[:50]})
        retrieved_docs = await self.retriever.retrieve(
            query=agent_input.user_message,
            top_k=5
        )
        
        # Format citations
        citations = [
            Citation(
                source_url=doc.get("source_url", ""),
                title=doc.get("title", "Unknown"),
                category=doc.get("category", "general"),
                snippet=doc.get("text", "")[:200],
                score=doc.get("score", 0.0)
            )
            for doc in retrieved_docs
        ]
        
        # Build context from retrieved documents
        context = self._build_context(retrieved_docs)
        user_context = self._format_user_context(agent_input.user_profile)
        
        # Create messages for LLM
        messages = [
            {"role": "system", "content": self._get_system_prompt()},
            {"role": "system", "content": f"User Context:\n{user_context}"},
            {"role": "system", "content": f"Retrieved Knowledge:\n{context}"},
            {"role": "user", "content": agent_input.user_message}
        ]
        
        if agent_input.conversation_summary:
            messages.insert(1, {
                "role": "system",
                "content": f"Previous conversation context:\n{agent_input.conversation_summary}"
            })
        
        # Get response from LLM
        self._log_tool_call("llm_call", {"model": self.model})
        response = await self._call_llm(messages)
        
        return self._create_output(
            answer=response,
            citations=citations,
            confidence=self._calculate_confidence(retrieved_docs)
        )
    
    def _build_context(self, docs: List[dict]) -> str:
        """Build context string from retrieved documents."""
        if not docs:
            return "No relevant documents found. Answering based on general knowledge."
        
        context_parts = []
        for i, doc in enumerate(docs, 1):
            title = doc.get("title", "Unknown Source")
            text = doc.get("text", "")
            category = doc.get("category", "general")
            context_parts.append(f"[{i}] {title} ({category}):\n{text}")
        
        return "\n\n".join(context_parts)
    
    def _calculate_confidence(self, docs: List[dict]) -> float:
        """Calculate confidence based on retrieval scores."""
        if not docs:
            return 0.5
        
        avg_score = sum(d.get("score", 0) for d in docs) / len(docs)
        return min(0.95, max(0.3, avg_score))
    
    def _get_system_prompt(self) -> str:
        base = super()._get_system_prompt()
        return base + """

When answering questions:
1. Use the retrieved knowledge to provide accurate information
2. Cite sources by referencing the document numbers [1], [2], etc.
3. If the retrieved documents don't contain relevant information, acknowledge this
4. Explain concepts in simple terms suitable for the user's experience level
5. Always include a brief educational context"""
