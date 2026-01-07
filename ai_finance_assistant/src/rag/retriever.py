import logging
from typing import List, Optional, Dict, Any
from pinecone import Pinecone

from ..core.config import settings
from .embeddings import EmbeddingsClient

logger = logging.getLogger(__name__)


class RAGRetriever:
    """Retriever for RAG using Pinecone vector database."""
    
    def __init__(self):
        self.embeddings = EmbeddingsClient()
        self.index_name = settings.pinecone_index
        self.top_k = settings.rag_top_k
        self.min_score = settings.rag_min_score
        
        # Initialize Pinecone
        try:
            self.pc = Pinecone(api_key=settings.pinecone_api_key)
            self.index = self.pc.Index(self.index_name)
            logger.info(f"Connected to Pinecone index: {self.index_name}")
        except Exception as e:
            logger.warning(f"Failed to connect to Pinecone: {e}")
            self.index = None
    
    async def retrieve(
        self,
        query: str,
        category: Optional[str] = None,
        top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant documents for a query."""
        if not self.index:
            logger.warning("Pinecone index not available, returning empty results")
            return []
        
        try:
            # Generate query embedding
            query_embedding = await self.embeddings.embed_text(query)
            
            # Build filter
            filter_dict = {}
            if category:
                filter_dict["category"] = category
            
            # Query Pinecone
            results = self.index.query(
                vector=query_embedding,
                top_k=top_k or self.top_k,
                include_metadata=True,
                filter=filter_dict if filter_dict else None
            )
            
            # Format results
            documents = []
            for match in results.get("matches", []):
                score = match.get("score", 0)
                if score >= self.min_score:
                    metadata = match.get("metadata", {})
                    documents.append({
                        "id": match.get("id"),
                        "score": score,
                        "text": metadata.get("text", ""),
                        "title": metadata.get("title", "Unknown"),
                        "source_url": metadata.get("source_url", ""),
                        "category": metadata.get("category", "general"),
                        "publish_date": metadata.get("publish_date", "")
                    })
            
            logger.info(f"Retrieved {len(documents)} documents for query")
            return documents
            
        except Exception as e:
            logger.error(f"Failed to retrieve documents: {e}")
            return []
    
    async def retrieve_with_reranking(
        self,
        query: str,
        category: Optional[str] = None,
        top_k: int = 10,
        final_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Retrieve documents with simple reranking based on keyword matching."""
        documents = await self.retrieve(query, category, top_k)
        
        if len(documents) <= final_k:
            return documents
        
        # Simple keyword-based reranking
        query_words = set(query.lower().split())
        
        for doc in documents:
            text_words = set(doc.get("text", "").lower().split())
            title_words = set(doc.get("title", "").lower().split())
            
            # Count keyword overlaps
            text_overlap = len(query_words & text_words)
            title_overlap = len(query_words & title_words)
            
            # Boost score based on overlaps
            doc["rerank_score"] = doc["score"] + (text_overlap * 0.01) + (title_overlap * 0.02)
        
        # Sort by rerank score
        documents.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
        
        return documents[:final_k]
