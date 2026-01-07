"""Script to seed the Pinecone knowledge base with financial education articles."""

import asyncio
import json
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rag.indexer import DocumentIndexer


async def main():
    """Seed the knowledge base with articles."""
    indexer = DocumentIndexer()
    
    # Load seed articles
    articles_path = Path(__file__).parent.parent / "src" / "data" / "seed_articles.json"
    
    if not articles_path.exists():
        print(f"Error: {articles_path} not found")
        return
    
    with open(articles_path) as f:
        articles = json.load(f)
    
    print(f"Indexing {len(articles)} articles...")
    
    total_chunks = 0
    for i, article in enumerate(articles):
        print(f"  [{i+1}/{len(articles)}] {article.get('title', 'Unknown')[:50]}...")
        try:
            chunks = await indexer.index_document(
                text=article.get("text", ""),
                title=article.get("title", "Unknown"),
                source_url=article.get("source_url", ""),
                category=article.get("category", "general"),
                publish_date=article.get("publish_date", "")
            )
            total_chunks += chunks
        except Exception as e:
            print(f"    Error: {e}")
    
    print(f"\nDone! Indexed {len(articles)} articles with {total_chunks} total chunks.")


if __name__ == "__main__":
    asyncio.run(main())
