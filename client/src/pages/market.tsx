import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { Search, TrendingUp, TrendingDown, Loader2, RefreshCw, Clock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { financeApi, MarketQuote } from "@/lib/financeApi";

function formatCurrency(value: number, decimals = 2): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

function formatLargeNumber(value: number): string {
  if (value >= 1e12) return `$${(value / 1e12).toFixed(2)}T`;
  if (value >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
  if (value >= 1e6) return `$${(value / 1e6).toFixed(2)}M`;
  return formatCurrency(value);
}

function QuoteCard({ quote, large = false }: { quote: MarketQuote; large?: boolean }) {
  const isPositive = quote.change >= 0;

  return (
    <Card className={large ? "" : ""} data-testid={`card-quote-${quote.ticker}`}>
      <CardContent className={large ? "pt-6" : "p-4"}>
        <div className="flex items-start justify-between mb-2">
          <div>
            <h3 className={`font-mono font-semibold ${large ? "text-2xl" : "text-lg"}`}>
              {quote.ticker}
            </h3>
            <p className="text-sm text-muted-foreground line-clamp-1">
              {quote.company_name}
            </p>
          </div>
          {quote.is_cached && (
            <Badge variant="secondary" className="text-xs">
              <Clock className="w-3 h-3 mr-1" />
              Cached
            </Badge>
          )}
        </div>

        <div className="flex items-end gap-3 mb-3">
          <span className={`font-mono font-bold ${large ? "text-4xl" : "text-2xl"}`}>
            {formatCurrency(quote.current_price)}
          </span>
          <div
            className={`flex items-center gap-1 ${
              isPositive
                ? "text-green-600 dark:text-green-400"
                : "text-red-600 dark:text-red-400"
            }`}
          >
            {isPositive ? (
              <TrendingUp className="w-4 h-4" />
            ) : (
              <TrendingDown className="w-4 h-4" />
            )}
            <span className="font-mono text-sm">
              {isPositive ? "+" : ""}
              {quote.change.toFixed(2)} ({isPositive ? "+" : ""}
              {quote.change_pct.toFixed(2)}%)
            </span>
          </div>
        </div>

        {large && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4 pt-4 border-t">
            <div>
              <p className="text-xs text-muted-foreground">Volume</p>
              <p className="font-mono text-sm">{quote.volume?.toLocaleString()}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Market Cap</p>
              <p className="font-mono text-sm">
                {quote.market_cap ? formatLargeNumber(quote.market_cap) : "N/A"}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">P/E Ratio</p>
              <p className="font-mono text-sm">
                {quote.pe_ratio ? quote.pe_ratio.toFixed(2) : "N/A"}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">52W Range</p>
              <p className="font-mono text-sm">
                {quote.fifty_two_week_low && quote.fifty_two_week_high
                  ? `$${quote.fifty_two_week_low.toFixed(0)} - $${quote.fifty_two_week_high.toFixed(0)}`
                  : "N/A"}
              </p>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export default function MarketPage() {
  const [searchTicker, setSearchTicker] = useState("");
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);

  const summaryQuery = useQuery({
    queryKey: ["/finance-api/market/summary"],
    queryFn: financeApi.getMarketSummary,
    refetchInterval: 60000,
  });

  const quoteQuery = useQuery({
    queryKey: ["/finance-api/market/quote", selectedTicker],
    queryFn: () => financeApi.getQuote(selectedTicker!),
    enabled: !!selectedTicker,
  });

  const historyQuery = useQuery({
    queryKey: ["/finance-api/market/history", selectedTicker],
    queryFn: () => financeApi.getHistory(selectedTicker!, "1mo"),
    enabled: !!selectedTicker,
  });

  const handleSearch = () => {
    if (searchTicker.trim()) {
      setSelectedTicker(searchTicker.trim().toUpperCase());
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      handleSearch();
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold mb-1" data-testid="text-market-title">
          Market Data
        </h1>
        <p className="text-muted-foreground">
          Real-time quotes and market information
        </p>
      </div>

      <div className="max-w-2xl mx-auto mb-8">
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground" />
            <Input
              placeholder="Enter a ticker symbol (e.g., AAPL, MSFT, GOOGL)"
              value={searchTicker}
              onChange={(e) => setSearchTicker(e.target.value.toUpperCase())}
              onKeyDown={handleKeyDown}
              className="pl-10 h-12 text-lg"
              data-testid="input-search-ticker"
            />
          </div>
          <Button
            onClick={handleSearch}
            disabled={!searchTicker.trim()}
            className="h-12 px-6"
            data-testid="button-search"
          >
            Search
          </Button>
        </div>
      </div>

      {selectedTicker && (
        <div className="mb-8">
          {quoteQuery.isLoading ? (
            <Card className="p-8">
              <div className="flex items-center justify-center">
                <Loader2 className="w-8 h-8 animate-spin text-primary" />
              </div>
            </Card>
          ) : quoteQuery.isError ? (
            <Card className="p-8">
              <div className="text-center text-muted-foreground">
                <p>Could not find quote for {selectedTicker}</p>
                <p className="text-sm mt-1">Please check the ticker symbol and try again</p>
              </div>
            </Card>
          ) : quoteQuery.data ? (
            <QuoteCard quote={quoteQuery.data} large />
          ) : null}

          {historyQuery.data && historyQuery.data.data.length > 0 && (
            <Card className="mt-4">
              <CardHeader>
                <CardTitle className="text-lg">Price History (1 Month)</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-5 gap-2 text-xs">
                  <div className="font-medium text-muted-foreground">Date</div>
                  <div className="font-medium text-muted-foreground text-right">Open</div>
                  <div className="font-medium text-muted-foreground text-right">High</div>
                  <div className="font-medium text-muted-foreground text-right">Low</div>
                  <div className="font-medium text-muted-foreground text-right">Close</div>
                </div>
                <div className="space-y-1 mt-2 max-h-48 overflow-y-auto">
                  {historyQuery.data.data.slice(-10).reverse().map((d) => (
                    <div key={d.date} className="grid grid-cols-5 gap-2 text-xs font-mono">
                      <div>{d.date}</div>
                      <div className="text-right">${d.open.toFixed(2)}</div>
                      <div className="text-right">${d.high.toFixed(2)}</div>
                      <div className="text-right">${d.low.toFixed(2)}</div>
                      <div className="text-right">${d.close.toFixed(2)}</div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Market Summary</h2>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => summaryQuery.refetch()}
            disabled={summaryQuery.isFetching}
            data-testid="button-refresh-summary"
          >
            <RefreshCw
              className={`w-4 h-4 mr-1 ${summaryQuery.isFetching ? "animate-spin" : ""}`}
            />
            Refresh
          </Button>
        </div>

        {summaryQuery.isLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <Card key={i} className="p-4 animate-pulse">
                <div className="h-4 bg-muted rounded w-1/3 mb-2" />
                <div className="h-8 bg-muted rounded w-2/3 mb-2" />
                <div className="h-4 bg-muted rounded w-1/2" />
              </Card>
            ))}
          </div>
        ) : summaryQuery.isError ? (
          <Card className="p-8">
            <div className="text-center text-muted-foreground">
              <p>Could not load market summary</p>
              <Button
                variant="link"
                onClick={() => summaryQuery.refetch()}
                className="mt-2"
              >
                Try again
              </Button>
            </div>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {summaryQuery.data?.indices.map((index) => (
              <QuoteCard key={index.ticker} quote={index} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
