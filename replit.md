# AI Finance Assistant

## Overview

A production-ready multi-agent financial advisory system with:
- **LangGraph orchestration** for intelligent agent routing
- **6 specialized AI agents**: Finance Q&A, Portfolio Analysis, Market Analysis, Goal Planning, News Synthesizer, Tax Education
- **RAG-powered knowledge base** with Pinecone vector DB and 50+ financial education articles
- **Real-time market data** via yFinance with caching
- **React frontend** with Chat, Portfolio, Market, and Goals pages

## Architecture

```
┌─────────────────────────────────────────────┐
│         React Frontend (Port 5000)          │
│  Chat | Portfolio | Market | Goals          │
└────────────────────┬────────────────────────┘
                     │ /finance-api proxy
┌────────────────────▼────────────────────────┐
│       Express Server (Port 5000)            │
│       Proxies to Python Backend             │
└────────────────────┬────────────────────────┘
                     │
┌────────────────────▼────────────────────────┐
│       Python FastAPI (Port 8000)            │
│       LangGraph Workflow Orchestrator       │
├─────────────────────────────────────────────┤
│  ┌─────────┐ ┌─────────┐ ┌─────────┐       │
│  │Finance  │ │Portfolio│ │ Market  │       │
│  │  Q&A    │ │Analysis │ │Analysis │       │
│  └─────────┘ └─────────┘ └─────────┘       │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐       │
│  │  Goal   │ │  News   │ │   Tax   │       │
│  │Planning │ │ Synth   │ │Education│       │
│  └─────────┘ └─────────┘ └─────────┘       │
├─────────────────────────────────────────────┤
│  OpenAI LLM | Pinecone RAG | yFinance      │
└─────────────────────────────────────────────┘
```

## Running the Application

### 1. Start the Node.js Frontend + Proxy
```bash
npm run dev
```
This runs on port 5000 and serves the React frontend.

### 2. Start the Python Backend (in a separate terminal)
```bash
cd ai_finance_assistant && python main.py
```
This runs on port 8000 and handles all AI/ML operations.

### 3. Seed the Knowledge Base (optional, first-time setup)
```bash
cd ai_finance_assistant && python scripts/seed_knowledge.py
```

## Project Structure

```
/
├── client/                    # React frontend
│   ├── src/
│   │   ├── pages/            # Chat, Portfolio, Market, Goals
│   │   ├── components/       # UI components, sidebar
│   │   ├── lib/              # API client (financeApi.ts)
│   │   └── hooks/            # Theme hook
├── server/                    # Express backend
│   └── routes.ts             # Proxy to Python backend
├── ai_finance_assistant/      # Python AI backend
│   ├── main.py               # FastAPI entry point
│   ├── config.yaml           # Configuration
│   ├── src/
│   │   ├── agents/           # 6 specialized agents
│   │   ├── api/              # FastAPI routes
│   │   ├── core/             # Config, schemas
│   │   ├── market/           # yFinance provider
│   │   ├── rag/              # Pinecone retriever
│   │   └── workflow/         # LangGraph orchestrator
│   ├── scripts/              # Knowledge base seeding
│   └── tests/                # Unit tests
└── design_guidelines.md       # Frontend design system
```

## API Endpoints (Python Backend)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Main chat interface |
| `/api/portfolio/analyze` | POST | Portfolio analysis |
| `/api/market/quote/{ticker}` | GET | Stock quote |
| `/api/market/history/{ticker}` | GET | Price history |
| `/api/market/summary` | GET | Major indices |
| `/api/goals/project` | POST | Goal projection |
| `/api/knowledge/search` | POST | RAG search |
| `/api/agents/status` | GET | Agent status |

## Environment Variables Required

- `OPENAI_API_KEY` - For embeddings
- `PINECONE_API_KEY` - Vector database
- `PINECONE_INDEX` - Index name (e.g., "finance-assistant")

## Recent Changes

- **2026-01-07**: Initial implementation with 6 AI agents, LangGraph workflow, RAG pipeline, and React frontend

## User Preferences

- Backend-first design for potential MCP server conversion
- Per-session memory only (no persistence across sessions)
- Educational disclaimers on all financial responses
- Pinecone for RAG with category filtering

## Tech Stack

- **Frontend**: React, TypeScript, TanStack Query, Tailwind CSS, shadcn/ui
- **Backend Proxy**: Express.js with http-proxy-middleware
- **AI Backend**: Python, FastAPI, LangGraph, OpenAI, Pinecone
- **Market Data**: yFinance with TTL caching
