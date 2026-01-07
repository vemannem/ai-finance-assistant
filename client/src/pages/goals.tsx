import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Target, Calculator, Loader2, AlertCircle, TrendingUp, DollarSign } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { financeApi, GoalRequest, GoalProjection } from "@/lib/financeApi";

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

interface GoalResult {
  projection: GoalProjection;
  explanation: string;
  disclaimer: string;
}

export default function GoalsPage() {
  const [targetAmount, setTargetAmount] = useState("100000");
  const [timeHorizon, setTimeHorizon] = useState("10");
  const [riskAppetite, setRiskAppetite] = useState<"conservative" | "moderate" | "aggressive">(
    "moderate"
  );
  const [initialInvestment, setInitialInvestment] = useState("0");
  const [monthlyContribution, setMonthlyContribution] = useState("0");

  const goalMutation = useMutation({
    mutationFn: (request: GoalRequest) => financeApi.projectGoal(request),
  });

  const handleCalculate = () => {
    const target = parseFloat(targetAmount);
    const years = parseInt(timeHorizon);
    const initial = parseFloat(initialInvestment) || 0;
    const monthly = parseFloat(monthlyContribution) || 0;
    
    if (isNaN(target) || target <= 0) return;
    if (isNaN(years) || years < 1 || years > 50) return;
    if (isNaN(initial) || initial < 0) return;
    if (isNaN(monthly) || monthly < 0) return;
    
    goalMutation.mutate({
      target_amount: target,
      time_horizon_years: years,
      risk_appetite: riskAppetite,
      initial_investment: initial,
      monthly_contribution: monthly,
    });
  };
  
  const isFormValid = () => {
    const target = parseFloat(targetAmount);
    const years = parseInt(timeHorizon);
    const initial = parseFloat(initialInvestment) || 0;
    const monthly = parseFloat(monthlyContribution) || 0;
    
    if (isNaN(target) || target <= 0) return false;
    if (isNaN(years) || years < 1 || years > 50) return false;
    if (isNaN(initial) || initial < 0) return false;
    if (isNaN(monthly) || monthly < 0) return false;
    return true;
  };
  
  const getValidationError = () => {
    const target = parseFloat(targetAmount);
    const years = parseInt(timeHorizon);
    const initial = parseFloat(initialInvestment) || 0;
    const monthly = parseFloat(monthlyContribution) || 0;
    
    if (isNaN(target) || target <= 0) return "Target amount must be a positive number";
    if (isNaN(years) || years < 1) return "Time horizon must be at least 1 year";
    if (years > 50) return "Time horizon cannot exceed 50 years";
    if (isNaN(initial) || initial < 0) return "Initial investment cannot be negative";
    if (isNaN(monthly) || monthly < 0) return "Monthly contribution cannot be negative";
    return null;
  };

  const validationError = getValidationError();
  const result = goalMutation.data as GoalResult | undefined;
  const projection = result?.projection;

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold mb-1" data-testid="text-goals-title">
          Goal Planning
        </h1>
        <p className="text-muted-foreground">
          Calculate what it takes to reach your financial goals
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Target className="w-5 h-5" />
              Define Your Goal
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div>
              <Label htmlFor="targetAmount">Target Amount</Label>
              <div className="relative mt-1">
                <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                <Input
                  id="targetAmount"
                  type="number"
                  value={targetAmount}
                  onChange={(e) => setTargetAmount(e.target.value)}
                  className="pl-9 font-mono"
                  placeholder="100000"
                  data-testid="input-target-amount"
                />
              </div>
            </div>

            <div>
              <Label htmlFor="timeHorizon">Time Horizon (Years)</Label>
              <Input
                id="timeHorizon"
                type="number"
                value={timeHorizon}
                onChange={(e) => setTimeHorizon(e.target.value)}
                className="mt-1 font-mono"
                placeholder="10"
                min="1"
                max="50"
                data-testid="input-time-horizon"
              />
            </div>

            <div>
              <Label>Risk Appetite</Label>
              <RadioGroup
                value={riskAppetite}
                onValueChange={(value) =>
                  setRiskAppetite(value as "conservative" | "moderate" | "aggressive")
                }
                className="mt-2 space-y-2"
              >
                <div className="flex items-center space-x-3 p-3 rounded-lg border">
                  <RadioGroupItem value="conservative" id="conservative" />
                  <Label htmlFor="conservative" className="flex-1 cursor-pointer">
                    <span className="font-medium">Conservative</span>
                    <span className="text-xs text-muted-foreground block">
                      Lower risk, ~4% expected return
                    </span>
                  </Label>
                </div>
                <div className="flex items-center space-x-3 p-3 rounded-lg border">
                  <RadioGroupItem value="moderate" id="moderate" />
                  <Label htmlFor="moderate" className="flex-1 cursor-pointer">
                    <span className="font-medium">Moderate</span>
                    <span className="text-xs text-muted-foreground block">
                      Balanced risk, ~7% expected return
                    </span>
                  </Label>
                </div>
                <div className="flex items-center space-x-3 p-3 rounded-lg border">
                  <RadioGroupItem value="aggressive" id="aggressive" />
                  <Label htmlFor="aggressive" className="flex-1 cursor-pointer">
                    <span className="font-medium">Aggressive</span>
                    <span className="text-xs text-muted-foreground block">
                      Higher risk, ~10% expected return
                    </span>
                  </Label>
                </div>
              </RadioGroup>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="initial">Initial Investment</Label>
                <div className="relative mt-1">
                  <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <Input
                    id="initial"
                    type="number"
                    value={initialInvestment}
                    onChange={(e) => setInitialInvestment(e.target.value)}
                    className="pl-9 font-mono"
                    placeholder="0"
                    data-testid="input-initial-investment"
                  />
                </div>
              </div>
              <div>
                <Label htmlFor="monthly">Monthly Contribution</Label>
                <div className="relative mt-1">
                  <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <Input
                    id="monthly"
                    type="number"
                    value={monthlyContribution}
                    onChange={(e) => setMonthlyContribution(e.target.value)}
                    className="pl-9 font-mono"
                    placeholder="0"
                    data-testid="input-monthly-contribution"
                  />
                </div>
              </div>
            </div>

            {validationError && (
              <p className="text-sm text-destructive" data-testid="text-validation-error">
                {validationError}
              </p>
            )}
            
            <Button
              onClick={handleCalculate}
              disabled={goalMutation.isPending || !isFormValid()}
              className="w-full"
              data-testid="button-calculate-goal"
            >
              {goalMutation.isPending ? (
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              ) : (
                <Calculator className="w-4 h-4 mr-2" />
              )}
              Calculate Projection
            </Button>
          </CardContent>
        </Card>

        <div className="space-y-6">
          {!projection && !goalMutation.isPending && (
            <Card className="h-full flex items-center justify-center">
              <div className="text-center p-8">
                <TrendingUp className="w-16 h-16 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-medium mb-2">Set Your Goals</h3>
                <p className="text-muted-foreground max-w-md">
                  Enter your target amount, time horizon, and risk appetite to see how much you
                  need to save each month to reach your goal.
                </p>
              </div>
            </Card>
          )}

          {goalMutation.isPending && (
            <Card className="h-full flex items-center justify-center">
              <div className="text-center p-8">
                <Loader2 className="w-16 h-16 text-primary mx-auto mb-4 animate-spin" />
                <h3 className="text-lg font-medium mb-2">Calculating...</h3>
                <p className="text-muted-foreground">Running projections and analysis</p>
              </div>
            </Card>
          )}

          {projection && (
            <>
              <Card className="bg-primary text-primary-foreground">
                <CardContent className="pt-6">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <p className="text-sm opacity-80">Monthly Contribution Needed</p>
                      <p
                        className="text-4xl font-mono font-bold"
                        data-testid="text-monthly-needed"
                      >
                        {formatCurrency(projection.monthly_contribution_needed)}
                      </p>
                    </div>
                    <Badge variant="secondary" className="text-primary">
                      {Math.round(projection.probability_of_success * 100)}% Success Rate
                    </Badge>
                  </div>
                  <div className="grid grid-cols-2 gap-4 pt-4 border-t border-primary-foreground/20">
                    <div>
                      <p className="text-xs opacity-80">Projected Amount</p>
                      <p className="font-mono font-semibold">
                        {formatCurrency(projection.projected_amount)}
                      </p>
                    </div>
                    <div>
                      <p className="text-xs opacity-80">Expected Return</p>
                      <p className="font-mono font-semibold">
                        {projection.projected_return_rate}% / year
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">Growth Milestones</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {projection.milestones
                      .filter((m) => m.year % Math.ceil(projection.milestones.length / 5) === 0 || m.year === projection.milestones.length)
                      .map((milestone) => (
                        <div
                          key={milestone.year}
                          className="flex items-center justify-between p-2 rounded-lg bg-muted/50"
                          data-testid={`milestone-year-${milestone.year}`}
                        >
                          <span className="text-sm">Year {milestone.year}</span>
                          <span className="font-mono font-medium">
                            {formatCurrency(milestone.projected_value)}
                          </span>
                        </div>
                      ))}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">AI Analysis</CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-48">
                    <p className="whitespace-pre-wrap text-sm leading-relaxed">
                      {result?.explanation}
                    </p>
                  </ScrollArea>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-sm">Assumptions</CardTitle>
                </CardHeader>
                <CardContent>
                  <ul className="text-xs text-muted-foreground space-y-1">
                    {projection.assumptions.map((assumption, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span className="text-muted-foreground">-</span>
                        {assumption}
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>

              <Alert>
                <AlertCircle className="w-4 h-4" />
                <AlertDescription className="text-xs">
                  {result?.disclaimer}
                </AlertDescription>
              </Alert>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
