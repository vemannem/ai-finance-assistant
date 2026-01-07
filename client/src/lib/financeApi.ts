const PYTHON_API_BASE = "/finance-api";

export interface Citation {
  source_url: string;
  title: string;
  category: string;
  snippet: string;
  score: number;
}

export interface UserProfile {
  risk_appetite: "conservative" | "moderate" | "aggressive";
  time_horizon: number;
  experience_level: "beginner" | "intermediate" | "advanced";
  age?: number;
  investment_goals?: string[];
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  user_profile?: UserProfile;
  context?: Record<string, unknown>;
}

export interface ChatResponse {
  message: string;
  conversation_id: string;
  citations: Citation[];
  agents_used: string[];
  structured_data?: Record<string, unknown>;
  disclaimer: string;
}

export interface PortfolioHolding {
  ticker: string;
  quantity: number;
  cost_basis?: number;
}

export interface MarketQuote {
  ticker: string;
  company_name: string;
  current_price: number;
  change: number;
  change_pct: number;
  volume: number;
  market_cap?: number;
  pe_ratio?: number;
  fifty_two_week_high?: number;
  fifty_two_week_low?: number;
  is_cached: boolean;
}

export interface MarketHistory {
  ticker: string;
  period: string;
  data: Array<{
    date: string;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
  }>;
}

export interface GoalRequest {
  target_amount: number;
  time_horizon_years: number;
  risk_appetite: "conservative" | "moderate" | "aggressive";
  initial_investment?: number;
  monthly_contribution?: number;
}

export interface GoalProjection {
  target_amount: number;
  projected_amount: number;
  time_horizon_years: number;
  monthly_contribution_needed: number;
  projected_return_rate: number;
  risk_level: string;
  probability_of_success: number;
  milestones: Array<{
    year: number;
    projected_value: number;
    total_contributed: number;
  }>;
  assumptions: string[];
}

export interface AgentStatus {
  name: string;
  status: "active" | "inactive" | "error" | "unavailable";
  description: string;
  capabilities: string[];
}

export interface PortfolioAnalysisResult {
  analysis: {
    total_value: number;
    total_cost: number;
    total_gain_loss: number;
    total_gain_loss_pct: number;
    holdings: Array<{
      ticker: string;
      company_name: string;
      quantity: number;
      current_price: number;
      current_value: number;
      gain_loss: number;
      gain_loss_pct: number;
      allocation_pct: number;
    }>;
    allocation: Record<string, number>;
    diversification_score: number;
    risk_classification: string;
  };
  summary: string;
  disclaimer: string;
}

async function apiRequest<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${PYTHON_API_BASE}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }
  
  return response.json();
}

export const financeApi = {
  chat: (request: ChatRequest): Promise<ChatResponse> =>
    apiRequest("/chat", { method: "POST", body: JSON.stringify(request) }),

  analyzePortfolio: (
    holdings: PortfolioHolding[],
    userProfile?: UserProfile
  ): Promise<PortfolioAnalysisResult> =>
    apiRequest("/portfolio/analyze", {
      method: "POST",
      body: JSON.stringify({ holdings, user_profile: userProfile }),
    }),

  getQuote: (ticker: string): Promise<MarketQuote> =>
    apiRequest(`/market/quote/${ticker}`),

  getHistory: (
    ticker: string,
    period: string = "1mo",
    interval: string = "1d"
  ): Promise<MarketHistory> =>
    apiRequest(`/market/history/${ticker}?period=${period}&interval=${interval}`),

  getMarketSummary: (): Promise<{ indices: MarketQuote[]; timestamp: string }> =>
    apiRequest("/market/summary"),

  projectGoal: (request: GoalRequest): Promise<{
    projection: GoalProjection;
    explanation: string;
    disclaimer: string;
  }> =>
    apiRequest("/goals/project", { method: "POST", body: JSON.stringify(request) }),

  searchKnowledge: (
    query: string,
    category?: string,
    topK: number = 5
  ): Promise<{ results: Citation[]; query: string; total_results: number }> =>
    apiRequest("/knowledge/search", {
      method: "POST",
      body: JSON.stringify({ query, category, top_k: topK }),
    }),

  getAgentStatus: (): Promise<AgentStatus[]> => apiRequest("/agents/status"),
  
  healthCheck: (): Promise<{ status: string; version: string }> =>
    apiRequest("/health"),
};
