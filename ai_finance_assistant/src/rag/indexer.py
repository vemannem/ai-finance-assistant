import logging
import json
from typing import List, Dict, Any
from pathlib import Path
import hashlib
from pinecone import Pinecone

from ..core.config import settings
from .embeddings import EmbeddingsClient

logger = logging.getLogger(__name__)


class DocumentIndexer:
    """Indexer for adding documents to the Pinecone vector database."""
    
    def __init__(self):
        self.embeddings = EmbeddingsClient()
        self.index_name = settings.pinecone_index
        self.chunk_size = settings.rag_chunk_size
        self.chunk_overlap = settings.rag_chunk_overlap
        
        # Initialize Pinecone
        try:
            self.pc = Pinecone(api_key=settings.pinecone_api_key)
            self.index = self.pc.Index(self.index_name)
            logger.info(f"Connected to Pinecone index for indexing: {self.index_name}")
        except Exception as e:
            logger.error(f"Failed to connect to Pinecone for indexing: {e}")
            self.index = None
    
    def chunk_text(self, text: str) -> List[str]:
        """Split text into overlapping chunks."""
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence ending in last 100 chars
                for punct in ['. ', '! ', '? ', '\n\n']:
                    last_punct = text[max(start, end - 100):end].rfind(punct)
                    if last_punct != -1:
                        end = max(start, end - 100) + last_punct + len(punct)
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - self.chunk_overlap
        
        return chunks
    
    def generate_id(self, text: str, metadata: Dict[str, Any]) -> str:
        """Generate unique ID for a document chunk."""
        content = f"{metadata.get('source_url', '')}-{metadata.get('title', '')}-{text[:100]}"
        return hashlib.md5(content.encode()).hexdigest()
    
    async def index_document(
        self,
        text: str,
        title: str,
        source_url: str,
        category: str,
        publish_date: str = ""
    ) -> int:
        """Index a single document."""
        if not self.index:
            logger.error("Pinecone index not available")
            return 0
        
        chunks = self.chunk_text(text)
        logger.info(f"Indexing document '{title}' with {len(chunks)} chunks")
        
        vectors = []
        for i, chunk in enumerate(chunks):
            embedding = await self.embeddings.embed_text(chunk)
            
            metadata = {
                "text": chunk,
                "title": title,
                "source_url": source_url,
                "category": category,
                "publish_date": publish_date,
                "chunk_index": i
            }
            
            doc_id = self.generate_id(chunk, metadata)
            
            vectors.append({
                "id": doc_id,
                "values": embedding,
                "metadata": metadata
            })
        
        # Upsert in batches
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch)
        
        return len(chunks)
    
    async def index_documents_from_file(self, file_path: Path) -> int:
        """Index documents from a JSON file."""
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return 0
        
        with open(file_path) as f:
            documents = json.load(f)
        
        total_chunks = 0
        for doc in documents:
            chunks = await self.index_document(
                text=doc.get("text", ""),
                title=doc.get("title", "Unknown"),
                source_url=doc.get("source_url", ""),
                category=doc.get("category", "general"),
                publish_date=doc.get("publish_date", "")
            )
            total_chunks += chunks
        
        logger.info(f"Indexed {len(documents)} documents with {total_chunks} total chunks")
        return total_chunks
    
    async def delete_by_category(self, category: str) -> None:
        """Delete all documents in a category."""
        if not self.index:
            return
        
        # Note: This requires Pinecone's delete by metadata feature
        try:
            self.index.delete(filter={"category": category})
            logger.info(f"Deleted documents in category: {category}")
        except Exception as e:
            logger.error(f"Failed to delete by category: {e}")
