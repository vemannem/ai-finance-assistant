import type { Express, Request, Response, NextFunction } from "express";
import { createServer, type Server } from "http";
import { createProxyMiddleware, Options } from "http-proxy-middleware";
import { storage } from "./storage";

// Mock data for when Python backend is unavailable
const mockAgentStatus = [
  {
    name: "Finance Q&A Agent",
    status: "unavailable",
    description: "Answers general financial questions using a curated knowledge base",
    capabilities: ["Answer questions about investing basics", "Explain financial concepts"]
  },
  {
    name: "Portfolio Analysis Agent", 
    status: "unavailable",
    description: "Analyzes investment portfolios for diversification, risk, and performance",
    capabilities: ["Calculate portfolio value", "Analyze diversification"]
  },
  {
    name: "Market Analysis Agent",
    status: "unavailable", 
    description: "Analyzes market data, stock quotes, and market trends",
    capabilities: ["Fetch stock quotes", "Analyze trends"]
  },
  {
    name: "Goal Planning Agent",
    status: "unavailable",
    description: "Helps plan and project financial goals",
    capabilities: ["Calculate savings goals", "Project growth"]
  },
  {
    name: "News Synthesizer Agent",
    status: "unavailable",
    description: "Synthesizes financial news and market context",
    capabilities: ["Summarize news", "Market context"]
  },
  {
    name: "Tax Education Agent",
    status: "unavailable",
    description: "Provides educational information about investment taxes",
    capabilities: ["Explain capital gains", "Tax-advantaged accounts"]
  }
];

const mockMarketSummary = {
  indices: [
    { ticker: "^GSPC", company_name: "S&P 500", current_price: 5800, change: 25.5, change_pct: 0.44, volume: 0, is_cached: false },
    { ticker: "^DJI", company_name: "Dow Jones", current_price: 42000, change: 150, change_pct: 0.36, volume: 0, is_cached: false },
    { ticker: "^IXIC", company_name: "NASDAQ", current_price: 19500, change: 85, change_pct: 0.44, volume: 0, is_cached: false }
  ],
  timestamp: new Date().toISOString()
};

export async function registerRoutes(
  httpServer: Server,
  app: Express
): Promise<Server> {
  // Proxy configuration for Python backend
  // Note: Express middleware at /finance-api strips the prefix, so we need to add /api
  const proxyOptions: Options = {
    target: "http://localhost:8000/api",
    changeOrigin: true,
    timeout: 120000,
    proxyTimeout: 120000,
    on: {
      error: (err, req, res) => {
        console.log(`Proxy error for ${(req as Request).url}: ${err.message}`);
        // Error handled by fallback middleware below
      },
    },
  };

  // Create proxy middleware
  const proxy = createProxyMiddleware(proxyOptions);

  // Fallback handler for when Python backend is unavailable
  const fallbackHandler = (req: Request, res: Response) => {
    const url = req.url || req.originalUrl;
    console.log(`Python backend unavailable for ${url}, returning fallback`);

    if (url.includes('/agents/status')) {
      return res.json(mockAgentStatus);
    }

    if (url.includes('/market/summary')) {
      return res.json(mockMarketSummary);
    }

    return res.status(503).json({
      error: "Python backend unavailable",
      detail: "The AI Finance Assistant Python backend is not running. Start it with: cd ai_finance_assistant && python main.py",
      message: "Service temporarily unavailable. Please ensure the Python backend is running."
    });
  };

  // Middleware to try proxy first, then fallback
  app.use("/finance-api", async (req: Request, res: Response, next: NextFunction) => {
    // Check if Python backend is available
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 2000);

    try {
      const response = await fetch("http://localhost:8000/api/agents/status", { 
        signal: controller.signal,
        method: "GET"
      });
      clearTimeout(timeout);
      if (response.ok) {
        // Backend is available, use proxy
        return proxy(req, res, next);
      }
      // Backend returned error, use fallback
      return fallbackHandler(req, res);
    } catch (err) {
      clearTimeout(timeout);
      // Backend unavailable, use fallback
      return fallbackHandler(req, res);
    }
  });

  return httpServer;
}
