// Optimization Results Component
"use client";

import { useMemo } from "react";
import { ArrowLeft, TrendingDown, DollarSign, Clock, Zap, Database, Route, Shield } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import {
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  TableCaption,
} from "@/components/ui/table";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import type { OptimizeResponse } from "@/types/workload";
import { formatCurrency } from "@/services/api";
import { cn } from "@/lib/utils";

interface OptimizationResultsProps {
  results: OptimizeResponse;
  onNewAnalysis: () => void;
}

const COLORS = ["#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4"];

const leverIcons: Record<string, React.ComponentType<{ className?: string }>> = {
  "Model Substitution": Zap,
  "Prompt Caching": Database,
  "Batch Processing": Clock,
  "Model Routing": Route,
  "Committed Capacity": Shield,
};

export function OptimizationResults({ results, onNewAnalysis }: OptimizationResultsProps) {
  const leverData = useMemo(() => {
    const breakdown: Record<string, number> = {};
    for (const workload of results.workload_results) {
      for (const lever of workload.lever_breakdown) {
        breakdown[lever.name] = (breakdown[lever.name] || 0) + lever.monthly_savings;
      }
    }
    return Object.entries(breakdown).map(([name, value], i) => ({
      name,
      value,
      color: COLORS[i % COLORS.length],
      icon: leverIcons[name] || Zap,
    }));
  }, [results.workload_results]);

  const totalSavings = results.monthly_savings;

  return (
    <div className="space-y-8">
      {/* Summary Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Current Monthly Spend</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{formatCurrency(results.current_monthly_total)}</div>
            <p className="text-xs text-muted-foreground">
              {formatCurrency(results.current_monthly_total * 12)}/year
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Optimized Monthly Spend</CardTitle>
            <TrendingDown className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {formatCurrency(results.recommended_monthly_total)}
            </div>
            <p className="text-xs text-muted-foreground">
              {formatCurrency(results.recommended_monthly_total * 12)}/year
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Monthly Savings</CardTitle>
            <TrendingDown className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {formatCurrency(totalSavings)}
            </div>
            <p className="text-xs text-muted-foreground">
              {results.current_monthly_total > 0
                ? `${((totalSavings / results.current_monthly_total) * 100).toFixed(1)}% reduction`
                : "—"}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Annual Savings</CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {formatCurrency(results.annual_savings)}
            </div>
            <p className="text-xs text-muted-foreground">
              Projected yearly savings
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Savings Breakdown Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Optimization Lever Contribution</CardTitle>
          <CardDescription>
            Monthly savings attributed to each optimization lever (applied sequentially to prevent double-counting)
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={leverData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" tickFormatter={(v: number) => formatCurrency(v)} />
                  <YAxis dataKey="name" type="category" width={160} />
                  <Tooltip
                    formatter={(value: any) => [value ? formatCurrency(value) : "$0", "Monthly Savings"]}
                    labelFormatter={(name: any) => String(name)}
                  />
                  <Bar dataKey="value">
                    {leverData.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={leverData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    nameKey="name"
                    label={({ name, percent }) => `${name} ${((percent || 0) * 100).toFixed(0)}%`}
                    labelLine={false}
                  >
                    {leverData.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value: any) => [value ? formatCurrency(value) : "$0", "Monthly Savings"]}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Workload Comparison Table */}
      <Card>
        <CardHeader>
          <CardTitle>Workload Comparison</CardTitle>
          <CardDescription>
            Per-workload breakdown showing current vs. recommended models and savings
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableCaption>
              Each row shows the optimization result for one workload line
            </TableCaption>
            <TableHeader>
              <TableRow>
                <TableHead>Workload</TableHead>
                <TableHead className="text-right">Current Model</TableHead>
                <TableHead className="text-right">Recommended Model</TableHead>
                <TableHead className="text-right">Current Cost</TableHead>
                <TableHead className="text-right">Optimized Cost</TableHead>
                <TableHead className="text-right">Monthly Savings</TableHead>
                <TableHead className="text-right">Savings %</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {results.workload_results.map((workload, i) => (
                <TableRow key={i}>
                  <TableCell className="font-medium">Workload #{i + 1}</TableCell>
                  <TableCell className="text-right font-mono text-sm">{workload.current_model}</TableCell>
                  <TableCell className="text-right font-mono text-sm text-green-600">
                    {workload.recommended_model}
                  </TableCell>
                  <TableCell className="text-right font-mono">
                    {formatCurrency(workload.current_cost.total_monthly_cost)}
                  </TableCell>
                  <TableCell className="text-right font-mono text-green-600">
                    {formatCurrency(workload.recommended_cost.total_monthly_cost)}
                  </TableCell>
                  <TableCell className="text-right font-mono text-green-600 font-semibold">
                    {formatCurrency(workload.monthly_savings)}
                  </TableCell>
                  <TableCell className="text-right">
                    {workload.current_cost.total_monthly_cost > 0
                      ? `${((workload.monthly_savings / workload.current_cost.total_monthly_cost) * 100).toFixed(1)}%`
                      : "—"}
                  </TableCell>
                </TableRow>
              ))}
              <TableRow className="bg-muted/50 font-bold">
                <TableCell>Total</TableCell>
                <TableCell />
                <TableCell />
                <TableCell className="text-right">
                  {formatCurrency(results.current_monthly_total)}
                </TableCell>
                <TableCell className="text-right text-green-600">
                  {formatCurrency(results.recommended_monthly_total)}
                </TableCell>
                <TableCell className="text-right text-green-600">
                  {formatCurrency(results.monthly_savings)}
                </TableCell>
                <TableCell className="text-right">
                  {results.current_monthly_total > 0
                    ? `${((results.monthly_savings / results.current_monthly_total) * 100).toFixed(1)}%`
                    : "—"}
                </TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Detailed Lever Breakdown per Workload */}
      {results.workload_results.map((workload, i) => (
        <Card key={i}>
          <CardHeader>
            <CardTitle>Workload #{i + 1} — Optimization Details</CardTitle>
            <CardDescription>{workload.recommendation_reason}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Lever Breakdown */}
            <div>
              <h4 className="font-medium mb-3">Optimization Levers Applied</h4>
              <div className="space-y-2">
                {workload.lever_breakdown.map((lever, li) => {
                  const LeverIcon = leverIcons[lever.name] || Zap;
                  return (
                    <Card key={li} className="border-l-4 border-l-primary">
                      <CardContent className="pt-4 pb-4 pr-4 pl-6">
                        <div className="flex items-start gap-3">
                          <LeverIcon
                            className="h-5 w-5 text-primary shrink-0 mt-0.5"
                          />
                          <div className="flex-1">
                            <div className="flex items-center justify-between">
                              <span className="font-medium">{lever.name}</span>
                              <span className="font-mono font-semibold text-green-600">
                                {formatCurrency(lever.monthly_savings)}/mo
                              </span>
                            </div>
                            <p className="text-sm text-muted-foreground mt-1">{lever.description}</p>
                            <div className="mt-2 flex flex-wrap gap-1">
                              {lever.assumptions.map((assumption, ai) => (
                                <span
                                  key={ai}
                                  className="text-xs px-2 py-0.5 rounded bg-muted text-muted-foreground"
                                >
                                  {assumption}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            </div>

            {/* Alternative Models */}
            {workload.alternative_models.length > 0 && (
              <div>
                <h4 className="font-medium mb-3">Alternative Model Options</h4>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Model</TableHead>
                      <TableHead className="text-right">Tier</TableHead>
                      <TableHead className="text-right">Monthly Cost</TableHead>
                      <TableHead className="text-right">Annual Cost</TableHead>
                      <TableHead>Trade-offs</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {workload.alternative_models.map((alt, ai) => (
                      <TableRow key={ai}>
                        <TableCell className="font-mono text-sm">
                          {alt.provider_id}/{alt.model_id}
                        </TableCell>
                        <TableCell className="text-right">
                          <span className={cn(
                            "px-2 py-0.5 rounded text-xs font-medium",
                            alt.tier === "frontier" && "bg-purple-100 text-purple-800",
                            alt.tier === "mid" && "bg-blue-100 text-blue-800",
                            alt.tier === "economical" && "bg-green-100 text-green-800",
                          )}>
                            {alt.tier}
                          </span>
                        </TableCell>
                        <TableCell className="text-right font-mono">
                          {formatCurrency(alt.monthly_cost)}
                        </TableCell>
                        <TableCell className="text-right font-mono">
                          {formatCurrency(alt.annual_cost)}
                        </TableCell>
                        <TableCell>
                          <ul className="text-sm text-muted-foreground space-y-1">
                            {alt.tradeoffs.map((t, ti) => (
                              <li key={ti}>• {t}</li>
                            ))}
                          </ul>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>
      ))}

      {/* Assumptions */}
      <Card>
        <CardHeader>
          <CardTitle>Key Assumptions</CardTitle>
          <CardDescription>
            All calculations are based on the following assumptions. Review carefully before making decisions.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="space-y-2">
            {results.assumptions.map((assumption, i) => (
              <li key={i} className="text-sm flex items-start gap-2">
                <span className="text-muted-foreground">•</span>
                <span>{assumption}</span>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>

      {/* Pricing Sources */}
      <Card>
        <CardHeader>
          <CardTitle>Pricing Sources</CardTitle>
          <CardDescription>
            All model pricing verified from official provider documentation as of 2025-01-15
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="space-y-1 text-sm">
            {results.pricing_sources.map((source, i) => (
              <li key={i} className="flex items-center gap-2">
                <span className="text-muted-foreground">•</span>
                <a href={source} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline">
                  {source}
                </a>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>

      {/* Action Buttons */}
      <div className="flex items-center justify-end gap-4">
        <Button variant="outline" onClick={onNewAnalysis}>
          <ArrowLeft className="mr-2 h-4 w-4" />
          New Analysis
        </Button>
        <Button variant="default">
          Save Report
        </Button>
        <Button variant="outline">
          Share Report
        </Button>
      </div>
    </div>
  );
}
