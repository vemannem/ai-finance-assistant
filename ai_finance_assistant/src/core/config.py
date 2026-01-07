import os
import yaml
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional

class Settings(BaseSettings):
    # API Keys
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    pinecone_api_key: str = Field(default="", alias="PINECONE_API_KEY")
    pinecone_index: str = Field(default="finance-assistant", alias="PINECONE_INDEX")
    
    # Replit AI Integrations (for chat)
    ai_integrations_openai_api_key: Optional[str] = Field(default=None, alias="AI_INTEGRATIONS_OPENAI_API_KEY")
    ai_integrations_openai_base_url: Optional[str] = Field(default=None, alias="AI_INTEGRATIONS_OPENAI_BASE_URL")
    
    # LLM Settings
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o"
    llm_max_tokens: int = 2048
    llm_temperature: float = 0.7
    
    # Embeddings
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    
    # RAG Settings
    rag_chunk_size: int = 1000
    rag_chunk_overlap: int = 200
    rag_top_k: int = 5
    rag_min_score: float = 0.7
    
    # Market Data
    market_cache_ttl: int = 300
    market_max_retries: int = 3
    market_timeout: int = 30
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Disclaimer
    disclaimer: str = """DISCLAIMER: This AI Finance Assistant is for educational purposes only 
and does not constitute financial advice. Always consult with a qualified 
financial advisor before making investment decisions. Past performance 
does not guarantee future results."""

    class Config:
        env_file = ".env"
        extra = "ignore"

    @classmethod
    def load_from_yaml(cls, config_path: Path = None) -> "Settings":
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / "config.yaml"
        
        settings_dict = {}
        if config_path.exists():
            with open(config_path) as f:
                yaml_config = yaml.safe_load(f)
                if yaml_config:
                    if "llm" in yaml_config:
                        settings_dict["llm_provider"] = yaml_config["llm"].get("provider", "openai")
                        settings_dict["llm_model"] = yaml_config["llm"].get("model", "gpt-4o")
                        settings_dict["llm_max_tokens"] = yaml_config["llm"].get("max_tokens", 2048)
                        settings_dict["llm_temperature"] = yaml_config["llm"].get("temperature", 0.7)
                    if "embeddings" in yaml_config:
                        settings_dict["embedding_model"] = yaml_config["embeddings"].get("model", "text-embedding-3-small")
                        settings_dict["embedding_dimensions"] = yaml_config["embeddings"].get("dimensions", 1536)
                    if "rag" in yaml_config:
                        settings_dict["rag_chunk_size"] = yaml_config["rag"].get("chunk_size", 1000)
                        settings_dict["rag_chunk_overlap"] = yaml_config["rag"].get("chunk_overlap", 200)
                        settings_dict["rag_top_k"] = yaml_config["rag"].get("top_k", 5)
                        settings_dict["rag_min_score"] = yaml_config["rag"].get("min_score", 0.7)
                    if "market" in yaml_config:
                        settings_dict["market_cache_ttl"] = yaml_config["market"].get("cache_ttl", 300)
                        settings_dict["market_max_retries"] = yaml_config["market"].get("max_retries", 3)
                        settings_dict["market_timeout"] = yaml_config["market"].get("timeout", 30)
                    if "disclaimer" in yaml_config:
                        settings_dict["disclaimer"] = yaml_config["disclaimer"]
        
        return cls(**settings_dict)

settings = Settings.load_from_yaml()
