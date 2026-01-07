import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Plus, Trash2, PieChart, Loader2, TrendingUp, TrendingDown, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { ScrollArea } from "@/components/ui/scroll-area";
import { financeApi, PortfolioHolding, PortfolioAnalysisResult } from "@/lib/financeApi";

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
  }).format(value);
}

function formatPercent(value: number): string {
  return `${value >= 0 ? "+" : ""}${value.toFixed(2)}%`;
}

export default function PortfolioPage() {
  const [holdings, setHoldings] = useState<PortfolioHolding[]>([
    { ticker: "AAPL", quantity: 10, cost_basis: 150 },
    { ticker: "VTI", quantity: 25, cost_basis: 220 },
    { ticker: "GOOGL", quantity: 5, cost_basis: 140 },
  ]);
  const [newTicker, setNewTicker] = useState("");
  const [newQuantity, setNewQuantity] = useState("");
  const [newCostBasis, setNewCostBasis] = useState("");

  const analyzeMutation = useMutation({
    mutationFn: () => financeApi.analyzePortfolio(holdings),
  });

  const addHolding = () => {
    if (!newTicker.trim() || !newQuantity.trim()) return;
    const qty = parseFloat(newQuantity);
    const cost = newCostBasis.trim() ? parseFloat(newCostBasis) : undefined;
    if (isNaN(qty) || qty <= 0) return;
    if (cost !== undefined && (isNaN(cost) || cost < 0)) return;
    
    setHoldings((prev) => [
      ...prev,
      {
        ticker: newTicker.trim().toUpperCase(),
        quantity: qty,
        cost_basis: cost,
      },
    ]);
    setNewTicker("");
    setNewQuantity("");
    setNewCostBasis("");
  };

  const removeHolding = (index: number) => {
    setHoldings((prev) => prev.filter((_, i) => i !== index));
  };

  const result = analyzeMutation.data;

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold mb-1" data-testid="text-portfolio-title">
          Portfolio Analysis
        </h1>
        <p className="text-muted-foreground">
          Enter your holdings to get AI-powered insights on allocation, diversification, and risk
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-1">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Holdings</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3 mb-4">
                {holdings.map((holding, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between p-3 rounded-lg bg-muted/50"
                    data-testid={`holding-${holding.ticker}`}
                  >
                    <div>
                      <span className="font-mono font-medium">{holding.ticker}</span>
                      <span className="text-sm text-muted-foreground ml-2">
                        {holding.quantity} shares
                      </span>
                      {holding.cost_basis && (
                        <span className="text-xs text-muted-foreground block">
                          Cost: ${holding.cost_basis}
                        </span>
                      )}
                    </div>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => removeHolding(idx)}
                      data-testid={`button-remove-${holding.ticker}`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                ))}
              </div>

              <div className="space-y-2 border-t pt-4">
                <Input
                  placeholder="Ticker (e.g., AAPL)"
                  value={newTicker}
                  onChange={(e) => setNewTicker(e.target.value.toUpperCase())}
                  data-testid="input-new-ticker"
                />
                <Input
                  type="number"
                  placeholder="Quantity"
                  value={newQuantity}
                  onChange={(e) => setNewQuantity(e.target.value)}
                  data-testid="input-new-quantity"
                />
                <Input
                  type="number"
                  placeholder="Cost basis (optional)"
                  value={newCostBasis}
                  onChange={(e) => setNewCostBasis(e.target.value)}
                  data-testid="input-new-cost"
                />
                <Button
                  onClick={addHolding}
                  disabled={!newTicker || !newQuantity}
                  className="w-full"
                  variant="secondary"
                  data-testid="button-add-holding"
                >
                  <Plus className="w-4 h-4 mr-2" />
                  Add Holding
                </Button>
              </div>

              <Button
                onClick={() => analyzeMutation.mutate()}
                disabled={holdings.length === 0 || analyzeMutation.isPending}
                className="w-full mt-4"
                data-testid="button-analyze-portfolio"
              >
                {analyzeMutation.isPending ? (
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <PieChart className="w-4 h-4 mr-2" />
                )}
                Analyze Portfolio
              </Button>
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-2">
          {!result && !analyzeMutation.isPending && (
            <Card className="h-full flex items-center justify-center">
              <div className="text-center p-8">
                <PieChart className="w-16 h-16 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-medium mb-2">Add Holdings & Analyze</h3>
                <p className="text-muted-foreground max-w-md">
                  Enter your portfolio holdings and click Analyze to get insights on allocation,
                  diversification, and risk assessment.
                </p>
              </div>
            </Card>
          )}

          {analyzeMutation.isPending && (
            <Card className="h-full flex items-center justify-center">
              <div className="text-center p-8">
                <Loader2 className="w-16 h-16 text-primary mx-auto mb-4 animate-spin" />
                <h3 className="text-lg font-medium mb-2">Analyzing Portfolio...</h3>
                <p className="text-muted-foreground">
                  Fetching market data and calculating metrics
                </p>
              </div>
            </Card>
          )}

          {result && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Card>
                  <CardContent className="pt-6">
                    <p className="text-sm text-muted-foreground mb-1">Total Value</p>
                    <p className="text-2xl font-mono font-semibold" data-testid="text-total-value">
                      {formatCurrency(result.analysis.total_value)}
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="pt-6">
                    <p className="text-sm text-muted-foreground mb-1">Total Gain/Loss</p>
                    <div className="flex items-center gap-2">
                      <p
                        className={`text-2xl font-mono font-semibold ${
                          result.analysis.total_gain_loss >= 0
                            ? "text-green-600 dark:text-green-400"
                            : "text-red-600 dark:text-red-400"
                        }`}
                        data-testid="text-gain-loss"
                      >
                        {formatCurrency(result.analysis.total_gain_loss)}
                      </p>
                      {result.analysis.total_gain_loss >= 0 ? (
                        <TrendingUp className="w-5 h-5 text-green-600 dark:text-green-400" />
                      ) : (
                        <TrendingDown className="w-5 h-5 text-red-600 dark:text-red-400" />
                      )}
                    </div>
                    <p
                      className={`text-sm ${
                        result.analysis.total_gain_loss_pct >= 0
                          ? "text-green-600 dark:text-green-400"
                          : "text-red-600 dark:text-red-400"
                      }`}
                    >
                      {formatPercent(result.analysis.total_gain_loss_pct)}
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="pt-6">
                    <p className="text-sm text-muted-foreground mb-1">Diversification</p>
                    <p className="text-2xl font-mono font-semibold" data-testid="text-diversification">
                      {result.analysis.diversification_score}/100
                    </p>
                    <Badge variant="secondary" className="mt-1">
                      {result.analysis.risk_classification}
                    </Badge>
                  </CardContent>
                </Card>
              </div>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">Holdings Breakdown</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b">
                          <th className="text-left py-2 font-medium">Ticker</th>
                          <th className="text-right py-2 font-medium">Qty</th>
                          <th className="text-right py-2 font-medium">Price</th>
                          <th className="text-right py-2 font-medium">Value</th>
                          <th className="text-right py-2 font-medium">Gain/Loss</th>
                          <th className="text-right py-2 font-medium">Alloc</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.analysis.holdings.map((h) => (
                          <tr key={h.ticker} className="border-b" data-testid={`row-${h.ticker}`}>
                            <td className="py-3">
                              <span className="font-mono font-medium">{h.ticker}</span>
                              <span className="text-muted-foreground text-xs block">
                                {h.company_name}
                              </span>
                            </td>
                            <td className="text-right font-mono">{h.quantity}</td>
                            <td className="text-right font-mono">
                              ${h.current_price.toFixed(2)}
                            </td>
                            <td className="text-right font-mono">
                              {formatCurrency(h.current_value)}
                            </td>
                            <td
                              className={`text-right font-mono ${
                                h.gain_loss >= 0
                                  ? "text-green-600 dark:text-green-400"
                                  : "text-red-600 dark:text-red-400"
                              }`}
                            >
                              {formatCurrency(h.gain_loss)}
                              <span className="text-xs block">
                                {formatPercent(h.gain_loss_pct)}
                              </span>
                            </td>
                            <td className="text-right font-mono">{h.allocation_pct}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">AI Analysis</CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-64">
                    <p className="whitespace-pre-wrap text-sm leading-relaxed">
                      {result.summary}
                    </p>
                  </ScrollArea>
                </CardContent>
              </Card>

              <Alert>
                <AlertCircle className="w-4 h-4" />
                <AlertDescription className="text-xs">
                  {result.disclaimer}
                </AlertDescription>
              </Alert>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
