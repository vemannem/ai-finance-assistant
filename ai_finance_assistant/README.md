# AI Finance Assistant

A production-ready multi-agent financial advisory system powered by LangGraph, RAG, and real-time market data.

## Features

- **6 Specialized AI Agents**:
  - Finance Q&A Agent - General financial education
  - Portfolio Analysis Agent - Portfolio evaluation and insights
  - Market Analysis Agent - Real-time market data and trends
  - Goal Planning Agent - Financial goal projections
  - News Synthesizer Agent - Financial news context
  - Tax Education Agent - Tax-related education

- **LangGraph Orchestration**: Intelligent routing to single or multiple agents based on query intent

- **RAG Knowledge Base**: Pinecone-powered vector search with 50+ financial education articles

- **Real-Time Market Data**: yFinance integration with caching and fallback handling

## Tech Stack

- **Backend**: Python, FastAPI
- **Orchestration**: LangGraph (StateGraph)
- **LLM**: OpenAI GPT-4o (via Replit AI Integrations)
- **Embeddings**: OpenAI text-embedding-3-small
- **Vector DB**: Pinecone
- **Market Data**: yFinance
- **Frontend**: React (separate)

## Setup

### 1. Environment Variables

Set the following environment variables:

```bash
OPENAI_API_KEY=your_openai_api_key           # For embeddings
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX=finance-assistant
AI_INTEGRATIONS_OPENAI_API_KEY=auto          # Replit provides this
AI_INTEGRATIONS_OPENAI_BASE_URL=auto         # Replit provides this
```

### 2. Install Dependencies

```bash
cd ai_finance_assistant
pip install -r requirements.txt
```

### 3. Seed Knowledge Base (Optional)

```bash
python scripts/seed_knowledge.py
```

### 4. Run the Server

```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Chat
```
POST /api/chat
{
  "message": "What is dollar-cost averaging?",
  "user_profile": {
    "risk_appetite": "moderate",
    "time_horizon": 10,
    "experience_level": "beginner"
  }
}
```

### Portfolio Analysis
```
POST /api/portfolio/analyze
{
  "holdings": [
    {"ticker": "AAPL", "quantity": 10, "cost_basis": 150.00},
    {"ticker": "VTI", "quantity": 50, "cost_basis": 200.00}
  ]
}
```

### Market Quote
```
GET /api/market/quote/AAPL
```

### Market History
```
GET /api/market/history/AAPL?period=1mo&interval=1d
```

### Market Summary
```
GET /api/market/summary
```

### Goal Projection
```
POST /api/goals/project
{
  "target_amount": 100000,
  "time_horizon_years": 10,
  "risk_appetite": "moderate"
}
```

### Knowledge Search
```
POST /api/knowledge/search
{
  "query": "retirement planning",
  "category": "retirement",
  "top_k": 5
}
```

### Agent Status
```
GET /api/agents/status
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    FastAPI Server                       │
├─────────────────────────────────────────────────────────┤
│                   LangGraph Workflow                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Normalize  │→│    Route     │→│   Execute    │→│ │
│  │    Input     │  │   Intent     │  │   Agents     │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
│                           ↓                             │
│  ┌──────────────────────────────────────────────────┐  │
│  │              Response Synthesizer                 │  │
│  └──────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────┤
│                   Specialized Agents                    │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐      │
│  │Finance  │ │Portfolio│ │ Market  │ │  Goal   │      │
│  │  Q&A    │ │Analysis │ │Analysis │ │Planning │      │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘      │
│  ┌─────────┐ ┌─────────┐                               │
│  │  News   │ │   Tax   │                               │
│  │Synth.   │ │Education│                               │
│  └─────────┘ └─────────┘                               │
├─────────────────────────────────────────────────────────┤
│                    External Services                    │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐             │
│  │  OpenAI  │  │ Pinecone │  │ yFinance │             │
│  │   LLM    │  │ VectorDB │  │  Market  │             │
│  └──────────┘  └──────────┘  └──────────┘             │
└─────────────────────────────────────────────────────────┘
```

## Testing

```bash
pytest tests/ -v --cov=src
```

## Disclaimer

This AI Finance Assistant is for **educational purposes only** and does not constitute financial advice. Always consult with a qualified financial advisor before making investment decisions. Past performance does not guarantee future results.
