# AI Finance Assistant - Technical Design Document

## 1. System Overview

The AI Finance Assistant is a multi-agent financial advisory system that combines:
- **LangGraph** for agent orchestration and workflow management
- **RAG (Retrieval-Augmented Generation)** for knowledge-based responses
- **Real-time market data** via yFinance
- **FastAPI** for RESTful API endpoints

### 1.1 Architecture Philosophy

- **Agent-First Design**: Each financial domain has a specialized agent
- **Single Responsibility**: Agents focus on their domain expertise
- **Orchestration Layer**: LangGraph manages routing and multi-agent coordination
- **Modularity**: Components are loosely coupled for easy extension

## 2. Component Architecture

### 2.1 Agent Layer

```
┌────────────────────────────────────────────────────────────┐
│                      BaseAgent                             │
│  - LLM client (OpenAI)                                     │
│  - Standard I/O (AgentInput → AgentOutput)                 │
│  - Tool call logging                                       │
│  - Citation handling                                       │
└────────────────────────────────────────────────────────────┘
                           ▲
         ┌─────────────────┼─────────────────┐
         │                 │                 │
┌────────────────┐ ┌────────────────┐ ┌────────────────┐
│ FinanceQAAgent │ │PortfolioAgent │ │ MarketAgent   │
│ - RAG retrieval│ │ - Price fetch │ │ - Quote fetch │
│ - Citations    │ │ - Metrics calc│ │ - History     │
└────────────────┘ └────────────────┘ └────────────────┘
         │                 │                 │
┌────────────────┐ ┌────────────────┐ ┌────────────────┐
│ GoalPlanAgent  │ │ NewsAgent     │ │ TaxAgent      │
│ - Projections  │ │ - RAG + news  │ │ - RAG + tax   │
│ - Milestones   │ │ - Context     │ │ - Education   │
└────────────────┘ └────────────────┘ └────────────────┘
```

### 2.2 Agent Input/Output Contracts

```python
class AgentInput:
    user_message: str
    user_profile: Optional[UserProfile]      # Risk, time horizon, experience
    conversation_summary: Optional[str]       # Rolling context
    portfolio_holdings: Optional[List[Holding]]
    tickers: Optional[List[str]]
    goal_amount: Optional[float]
    goal_horizon: Optional[int]

class AgentOutput:
    answer_text: str                         # Main response
    structured_data: Optional[Dict]          # Charts, tables
    citations: List[Citation]                # RAG sources
    tool_calls_made: List[str]               # Transparency log
    agent_name: str
    confidence: float
```

### 2.3 LangGraph Workflow

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Normalize   │ →  │    Route     │ →  │   Execute    │ →  │  Synthesize  │
│    Input     │    │   Intent     │    │   Agents     │    │   Response   │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
      │                   │                   │                   │
      │                   │                   │                   │
      ▼                   ▼                   ▼                   ▼
- Validate input    - LLM classifies    - Run selected     - Merge outputs
- Generate ID       - Select 1-3 agents - Parallel exec    - Add citations
- Extract tickers   - Multi-agent path  - Error handling   - Add disclaimer
```

**State Schema:**
```python
class WorkflowState:
    # Input
    user_message: str
    user_profile: Optional[UserProfile]
    conversation_id: Optional[str]
    conversation_history: List[Dict]
    
    # Context
    portfolio_holdings: Optional[List]
    tickers: Optional[List[str]]
    goal_amount: Optional[float]
    
    # Routing
    intent: Optional[str]
    agents_to_call: List[str]
    
    # Outputs
    agent_outputs: Dict[str, Any]
    final_response: Optional[str]
    citations: List[Citation]
```

## 3. RAG Pipeline

### 3.1 Document Processing

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Article   │ →  │   Chunk     │ →  │   Embed     │ →  │   Index     │
│   (JSON)    │    │ (1000 char) │    │ (1536 dim)  │    │ (Pinecone)  │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

**Chunking Strategy:**
- Chunk size: 1000 characters
- Overlap: 200 characters
- Sentence boundary preservation

**Metadata Schema:**
```python
{
    "text": str,           # Chunk content
    "title": str,          # Document title
    "source_url": str,     # Original URL
    "category": str,       # stocks, bonds, taxes, retirement, etc.
    "publish_date": str,   # ISO date
    "chunk_index": int     # Position in document
}
```

### 3.2 Retrieval

**Query Flow:**
1. Embed user query
2. Query Pinecone with optional category filter
3. Filter by minimum score (0.7)
4. Return top-k results with metadata

**Category Support:**
- stocks, etfs, bonds
- retirement
- taxes
- investing
- budgeting
- news

### 3.3 Citation Format

```python
class Citation:
    source_url: str
    title: str
    category: str
    snippet: str          # First 200 chars
    score: float          # Similarity score
```

## 4. Market Data Module

### 4.1 Provider Interface

```python
class BaseMarketDataProvider(ABC):
    async def get_quote(ticker: str) -> MarketQuote
    async def get_history(ticker: str, period: str) -> MarketHistory
    async def get_market_summary() -> MarketSummary
```

### 4.2 Caching Strategy

| Data Type | Cache TTL | Fallback |
|-----------|-----------|----------|
| Quotes | 5 minutes | Return stale + indicator |
| History | 10 minutes | Return stale |
| Summary | 1 minute | Partial data OK |

### 4.3 Error Handling

- **Retry**: 3 attempts with exponential backoff
- **Graceful Degradation**: Return cached data with `is_cached=True` flag
- **Fallback**: If all retries fail, return error message to agent

## 5. API Design

### 5.1 Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Main chat interface |
| `/api/portfolio/analyze` | POST | Portfolio analysis |
| `/api/market/quote/{ticker}` | GET | Single stock quote |
| `/api/market/history/{ticker}` | GET | Price history |
| `/api/market/summary` | GET | Major indices |
| `/api/goals/project` | POST | Goal projection |
| `/api/knowledge/search` | POST | RAG search |
| `/api/agents/status` | GET | Agent status |

### 5.2 Response Format

All responses include:
- Main content (message, data)
- Structured data for visualization (when applicable)
- Citations (for RAG-based responses)
- Disclaimer

## 6. Memory Strategy

**Phase 1: Per-Session Memory (Option A)**

- Conversation history stored in LangGraph state
- Rolling window of last 10 messages
- Summarization for longer context
- No persistence between sessions

**Future Options:**
- Option B: SQLite for user profiles
- Option C: Pinecone namespace for user preferences

## 7. Security & Configuration

### 7.1 Environment Variables

**Secrets (Required):**
- `OPENAI_API_KEY` - For embeddings
- `PINECONE_API_KEY` - Vector database
- `PINECONE_INDEX` - Index name

**Replit AI Integrations (Auto-configured):**
- `AI_INTEGRATIONS_OPENAI_API_KEY` - For chat LLM
- `AI_INTEGRATIONS_OPENAI_BASE_URL` - Replit proxy

### 7.2 Configuration File

`config.yaml` for non-sensitive settings:
- LLM model and parameters
- Embedding model and dimensions
- RAG chunk size and retrieval parameters
- Cache TTL values
- Logging level

## 8. Compliance & Safety

### 8.1 Disclaimers

Every response includes:
```
DISCLAIMER: This AI Finance Assistant is for educational purposes only 
and does not constitute financial advice. Always consult with a qualified 
financial advisor before making investment decisions.
```

### 8.2 Response Guidelines

- No specific buy/sell recommendations
- Educational framing for all advice
- Risk considerations included
- Source attribution for factual claims

## 9. Performance Considerations

### 9.1 Latency Targets

| Operation | Target | Strategy |
|-----------|--------|----------|
| Quote fetch | < 500ms | Caching |
| RAG retrieval | < 300ms | Pinecone |
| Agent response | < 3s | Streaming (future) |
| Multi-agent | < 5s | Parallel execution |

### 9.2 Scaling Considerations

- Stateless API design
- External state (Pinecone)
- Horizontal scaling possible
- Rate limiting on external APIs

## 10. Testing Strategy

### 10.1 Test Categories

- **Unit Tests**: Agent logic, calculations, routing
- **Integration Tests**: API endpoints with mocks
- **Coverage Target**: 80%+

### 10.2 Mocking Strategy

- yFinance: Mock responses for consistent testing
- OpenAI: Mock LLM calls
- Pinecone: Mock vector operations

## 11. Future Enhancements (Out of Scope for Phase 1)

- [ ] Streaming responses
- [ ] Multi-session persistence
- [ ] User authentication
- [ ] Portfolio persistence
- [ ] Real-time WebSocket updates
- [ ] Alpha Vantage provider
- [ ] MCP server integration
