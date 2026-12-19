"use client";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from "recharts";
import type { OptimizeResponse } from "@/types/workload";
import { formatCurrency } from "@/services/api";

interface CostComparisonChartProps {
  results: OptimizeResponse;
}

export function CostComparisonChart({ results }: CostComparisonChartProps) {
  const currentCost = Number(results.current_monthly_total);
  const optimizedCost = Number(results.recommended_monthly_total);
  const savings = Number(results.monthly_savings);
  const hasSavings = savings > 0;

  const chartData = [
    { name: "Current", value: currentCost, fill: "#ef4444" },
    { name: "Optimized", value: optimizedCost, fill: "#10b981" },
  ];

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <div>
          <CardTitle>Current vs Optimized Monthly Cost</CardTitle>
          <CardDescription>
            Comparison of your current LLM spend versus the optimized configuration.
          </CardDescription>
        </div>
        <div className="flex items-center gap-2 text-sm">
          <span className={`font-medium ${hasSavings ? "text-green-600" : "text-muted-foreground"}`}>
            {hasSavings ? "Savings: " : "No savings: "}
          </span>
          <span className={`font-mono font-semibold ${hasSavings ? "text-green-600" : "text-muted-foreground"}`}>
            {formatCurrency(savings)}
          </span>
        </div>
      </CardHeader>
      <CardContent>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} className="stroke-border" />
              <XAxis dataKey="name" className="text-sm font-medium" />
              <YAxis
                label={{ value: "Monthly Cost (USD)", angle: -90, position: "insideLeft" }}
                tickFormatter={(val) => `$${val}`}
                className="text-xs"
                domain={["auto", "auto"]}
              />
              <Tooltip
                labelFormatter={((label: unknown) => String(label)) as unknown as (label: React.ReactNode, payload: readonly unknown[]) => React.ReactNode}
                formatter={((value: unknown) => formatCurrency(Number(value))) as unknown as (value: unknown, name: unknown, item: unknown, index: number, payload: unknown) => React.ReactNode}
                contentStyle={{ borderRadius: 8, border: "1px solid hsl(var(--border))" }}
              />
              <Legend verticalAlign="top" align="center" />
              {chartData.map((entry) => (
                <Bar key={entry.name} dataKey="value" fill={entry.fill} radius={[4, 4, 0, 0]} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}
