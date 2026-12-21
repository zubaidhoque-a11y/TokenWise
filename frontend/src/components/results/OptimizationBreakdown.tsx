"use client";

import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  TableCaption,
} from "@/components/ui/table";
import { Alert, AlertDescription } from "@/components/ui/alert";
import type { RenderableText, TooltipContentProps } from "recharts";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LabelList,
} from "recharts";
import { DollarSign, TrendingDown, Check, HelpCircle } from "lucide-react";
import type { OptimizeResponse, WorkloadItem, OptimizationLever } from "@/types/workload";
import { formatCurrency } from "@/services/api";

const STRATEGY_INFO: Record<string, { label: string; explanation: string; icon: React.ComponentType<{ className?: string }> }> = {
  "Model Substitution": {
    label: "Model Substitution",
    explanation: "Switch to a compatible model that completes your task at a lower estimated cost.",
    icon: TrendingDown,
  },
  "Prompt Caching": {
    label: "Prompt Caching",
    explanation: "Cache repeated prompt prefixes to avoid paying the full input cost repeatedly when provider caching is supported.",
    icon: HelpCircle,
  },
  "Batch Processing": {
    label: "Batch Processing",
    explanation: "Process eligible requests asynchronously through supported batch APIs for lower pricing.",
    icon: TrendingDown,
  },
  "Model Routing": {
    label: "Model Routing",
    explanation: "Route a portion of traffic to a cheaper alternative model based on workload requirements.",
    icon: TrendingDown,
  },
  "Committed Capacity": {
    label: "Committed Capacity",
    explanation: "Apply committed-capacity pricing assumption to eligible usage for a flat discount.",
    icon: DollarSign,
  },
};

interface AggregatedStrategy {
  name: string;
  label: string;
  explanation: string;
  icon: React.ComponentType<{ className?: string }>;
  totalSavings: number;
  workloadCount: number;
  applied: boolean;
  assumptions: string[];
}

interface OptimizationBreakdownProps {
  results: OptimizeResponse;
  workloads: WorkloadItem[];
}

export function OptimizationBreakdown({ results }: OptimizationBreakdownProps) {
  const strategyMap = new Map<string, AggregatedStrategy>();

  const allStrategies = [
    "Model Substitution",
    "Prompt Caching",
    "Batch Processing",
    "Model Routing",
    "Committed Capacity",
  ];

  allStrategies.forEach((name) => {
    const info = STRATEGY_INFO[name];
    strategyMap.set(name, {
      name,
      label: info.label,
      explanation: info.explanation,
      icon: info.icon,
      totalSavings: 0,
      workloadCount: 0,
      applied: false,
      assumptions: [],
    });
  });

  results.workload_results.forEach((wr) => {
    wr.lever_breakdown.forEach((lever: OptimizationLever) => {
      const existing = strategyMap.get(lever.name);
      if (existing) {
        existing.totalSavings += Number(lever.monthly_savings);
        existing.workloadCount += 1;
        if (lever.monthly_savings > 0) {
          existing.applied = true;
        }
        lever.assumptions.forEach((a) => {
          if (!existing.assumptions.includes(a)) {
            existing.assumptions.push(a);
          }
        });
      }
    });
  });

  const strategies = Array.from(strategyMap.values());
  const appliedStrategies = strategies.filter((s) => s.applied && s.totalSavings > 0);
  const notAppliedStrategies = strategies.filter((s) => !s.applied || s.totalSavings <= 0);
  const totalMonthlySavings = Number(results.monthly_savings);
  const hasAnySavings = appliedStrategies.length > 0;

  const strategyChartData = appliedStrategies.map((s) => ({
    name: s.label,
    savings: s.totalSavings,
  }));
  const maxSavings = Math.max(...strategyChartData.map((s) => s.savings), 1);

  function StrategySavingsTooltip({
    active,
    payload,
    label,
  }: TooltipContentProps) {
    if (!active || !payload || payload.length === 0) return null;
    const entry = payload[0];
    const savings = typeof entry?.payload?.savings === "number" ? entry.payload.savings : 0;
    const pct = totalMonthlySavings > 0 ? ((savings / totalMonthlySavings) * 100).toFixed(1) : "0.0";
    return (
      <div className="bg-card border border-border p-3 rounded-lg shadow-md">
        <div className="text-sm font-medium text-foreground mb-1">{String(label || "")}</div>
        <div className="flex items-baseline gap-1">
          <span className="font-mono font-semibold text-green-600">
            {formatCurrency(savings)}/mo
          </span>
          <span className="text-xs text-muted-foreground">({pct}% of total)</span>
        </div>
      </div>
    );
  }

  const summaryCards = (
    <div className="grid gap-4 md:grid-cols-3">
      <Card>
        <CardHeader>
          <CardTitle>Strategies Applied</CardTitle>
          <CardDescription>
            Optimization levers with positive savings
          </CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between">
          <div>
            <p className="text-2xl font-bold">{appliedStrategies.length}</p>
            <p className="text-xs text-muted-foreground">of {strategies.length} available</p>
          </div>
          <div className="h-8 w-8 rounded-full bg-green-100 flex items-center justify-center text-green-600">
            <Check className="h-5 w-5" />
          </div>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Total Monthly Savings</CardTitle>
          <CardDescription>
            From all applied optimization levers
          </CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between">
          <div>
            <p className="text-2xl font-bold text-green-600">{formatCurrency(totalMonthlySavings)}</p>
            <p className="text-xs text-muted-foreground">
              {totalMonthlySavings > 0
                ? `(${((totalMonthlySavings / Number(results.current_monthly_total)) * 100).toFixed(1)}% of current cost)`
                : "—"}
            </p>
          </div>
          <TrendingDown className="h-5 w-5 text-green-600" />
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Most Impactful Strategy</CardTitle>
          <CardDescription>
            Strategy with highest savings contribution
          </CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between">
          <div>
            <p className="text-sm font-semibold truncate max-w-[120px]">
              {appliedStrategies.length > 0
                ? appliedStrategies.reduce((a, b) => (a.totalSavings > b.totalSavings ? a : b)).label
                : "—"}
            </p>
            <p className="text-xs text-muted-foreground">
              {appliedStrategies.length > 0
                ? formatCurrency(
                    appliedStrategies.reduce((a, b) => (a.totalSavings > b.totalSavings ? a : b)).totalSavings
                  )
                : "—"}
            </p>
          </div>
          <DollarSign className="h-5 w-5 text-muted-foreground" />
        </CardContent>
      </Card>
    </div>
  );

  const savingsContent = (
    <>
      <Card>
        <CardHeader>
          <CardTitle>Savings by Optimization Strategy</CardTitle>
          <CardDescription>
            Monthly savings contributed by each applied optimization lever.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={strategyChartData}
                layout="vertical"
                margin={{ left: 88, right: 120, top: 16, bottom: 16 }}
                barCategoryGap={24}
              >
                <CartesianGrid strokeDasharray="3 3" horizontal={false} className="stroke-border" />
                <YAxis
                  dataKey="name"
                  type="category"
                  width={88}
                  tickLine={false}
                  axisLine={false}
                  tick={{ fill: "#334155", fontSize: 11, fontWeight: 500 }}
                />
                <XAxis
                  type="number"
                  domain={[0, maxSavings * 1.35]}
                  tick={{ fill: "#647488", fontSize: 10 }}
                  tickFormatter={(val) =>
                    `$${val.toFixed(0).replace(/\B(?=(\d{3})+(?!\d))/g, ",")}`
                  }
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  content={StrategySavingsTooltip}
                  cursor={{ fill: "transparent" }}
                />
                <LabelList
                  dataKey="savings"
                  position="right"
                  offset={8}
                  formatter={(label: RenderableText): string =>
                    formatCurrency(
                      typeof label === "number" ? label : Number(label as number | string) || 0
                    )
                  }
                  fill="#334155"
                  fontSize={11}
                  fontWeight={600}
                />
                <Bar dataKey="savings" fill="#3b82f6" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Strategy Details</CardTitle>
          <CardDescription>
            Breakdown of each optimization lever applied to your workloads.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-hidden">
            <Table>
              <TableCaption>
                Optimization lever savings by strategy
              </TableCaption>
              <TableHeader>
                <TableRow>
                  <TableHead>Strategy</TableHead>
                  <TableHead className="text-center">Workloads</TableHead>
                  <TableHead className="text-right">Monthly Savings</TableHead>
                  <TableHead className="text-right">% of Total Savings</TableHead>
                  <TableHead className="text-center">Applied</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {strategies.map((s) => {
                  const pct =
                    totalMonthlySavings > 0 ? (s.totalSavings / totalMonthlySavings) * 100 : 0;
                  return (
                    <TableRow key={s.name}>
                      <TableCell className="font-medium">
                        <div className="flex items-center gap-2">
                          <s.icon className="h-4 w-4 text-muted-foreground" />
                          {s.label}
                        </div>
                      </TableCell>
                      <TableCell className="text-center">
                        {s.workloadCount}
                      </TableCell>
                      <TableCell className={`text-right font-mono ${s.totalSavings > 0 ? "text-green-600" : "text-muted-foreground"}`}>
                        {formatCurrency(s.totalSavings)}
                      </TableCell>
                      <TableCell className="text-right font-mono text-sm">
                        {totalMonthlySavings > 0 ? `${pct.toFixed(1)}%` : "—"}
                      </TableCell>
                      <TableCell className="text-center">
                        <Badge variant={s.applied ? "default" : "secondary"}>
                          {s.applied ? "Applied" : "Not Applied"}
                        </Badge>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>
        </CardContent>
        <CardFooter className="border-t border-border">
          <p className="text-xs text-muted-foreground">
            Strategies are applied to mutually exclusive traffic portions to
            prevent double-counting. Savings percentages use your original
            current monthly cost as the common denominator. Committed Capacity
            reflects a modeling assumption (20% discount), not a verified
            provider discount.
          </p>
        </CardFooter>
      </Card>

      {/* Assumptions & Disclosures */}
      <Card>
        <CardHeader>
          <CardTitle>Assumptions &amp; Disclosures</CardTitle>
          <CardDescription>
            Modeling assumptions used in optimization calculations.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            {appliedStrategies.flatMap((s) => s.assumptions).length > 0 ? (
              <ul className="text-sm text-muted-foreground space-y-1 list-disc list-inside">
                {appliedStrategies
                  .flatMap((s) => s.assumptions)
                  .filter((a, i, arr) => arr.indexOf(a) === i)
                  .map((a) => (
                    <li key={a}>{a}</li>
                  ))}
              </ul>
            ) : (
              <p className="text-xs text-muted-foreground">
                No assumptions recorded for applied strategies.
              </p>
            )}
          </div>
        </CardContent>
      </Card>
    </>
  );

  const noSavingsContent = (
    <Card>
      <CardHeader>
        <CardTitle>No Optimization Opportunities Found</CardTitle>
      </CardHeader>
      <CardContent className="text-center py-8">
        <Alert variant="default">
          <AlertDescription>
            Your current workload configuration already uses the most cost-effective
            models available for your quality requirements. No additional savings
            opportunities were identified.
          </AlertDescription>
        </Alert>
        <p className="mt-4 text-sm text-muted-foreground">
          This can happen when your workloads are already on the cheapest
          quality-compatible models, or when optimization levers (caching, batching,
          routing, committed capacity) are not supported by your selected models.
        </p>
      </CardContent>
    </Card>
  );

  const notAppliedContent = notAppliedStrategies.length > 0 ? (
    <Card>
      <CardHeader>
        <CardTitle>Strategies Not Applied</CardTitle>
        <CardDescription>
          Optimization levers that were evaluated but not applied to your workloads.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {notAppliedStrategies.map((s) => (
            <div key={s.name} className="flex items-start justify-between gap-4 p-3 bg-muted/50 rounded-lg border border-border/50">
              <div>
                <h4 className="font-medium text-sm">{s.label}</h4>
                <p className="text-xs text-muted-foreground">{s.explanation}</p>
              </div>
              <Badge variant="secondary">Not Applied</Badge>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  ) : null;

  return (
    <div className="space-y-6">
      {summaryCards}
      {hasAnySavings ? savingsContent : noSavingsContent}
      {notAppliedContent}
    </div>
  );
}
