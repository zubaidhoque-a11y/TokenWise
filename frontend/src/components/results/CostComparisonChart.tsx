"use client";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import type { RenderableText } from "recharts";
import {
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
  LabelList,
} from "recharts";
import type { OptimizeResponse } from "@/types/workload";
import { formatCurrency } from "@/services/api";

interface CostComparisonChartProps {
  results: OptimizeResponse;
}

const CURRENT_COLOR = "#64748b"; // neutral slate
const OPTIMIZED_COLOR = "#3b82f6"; // TokenWise blue

export function CostComparisonChart({ results }: CostComparisonChartProps) {
  const currentCost = Number(results.current_monthly_total);
  const optimizedCost = Number(results.recommended_monthly_total);
  const savings = Number(results.monthly_savings);
  const pctReduction = currentCost > 0 ? (savings / currentCost) * 100 : 0;
  const hasSavings = savings > 0;

  const chartData = [
    { name: "Current Monthly Cost", value: currentCost, fill: CURRENT_COLOR },
    { name: "Optimized Monthly Cost", value: optimizedCost, fill: OPTIMIZED_COLOR },
  ];

  const maxValue = Math.max(currentCost, optimizedCost, 1);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <div>
          <CardTitle>Current vs Optimized Monthly Cost</CardTitle>
          <CardDescription>
            Comparison of your current LLM spend versus the optimized configuration.
          </CardDescription>
        </div>
        <div className="flex items-center gap-3 text-sm">
          <span className={`font-medium ${hasSavings ? "text-green-600" : "text-muted-foreground"}`}>
            {hasSavings ? "Monthly Savings:" : "No Savings:"}
          </span>
          <span className={`font-mono font-semibold ${hasSavings ? "text-green-600" : "text-muted-foreground"}`}>
            {formatCurrency(savings)}
          </span>
          {hasSavings && (
            <span className="font-medium text-muted-foreground">
              ({pctReduction.toFixed(1)}% reduction)
            </span>
          )}
        </div>
      </CardHeader>
      <CardContent>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              layout="vertical"
              margin={{ left: 6, right: 130, top: 16, bottom: 16 }}
              barCategoryGap={24}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} className="stroke-border" />
              <YAxis
                dataKey="name"
                type="category"
                width={140}
                tickLine={false}
                axisLine={false}
                tick={{ fill: "#334155", fontSize: 13, fontWeight: 500 }}
              />
              <XAxis
                type="number"
                domain={[0, maxValue * 1.4]}
                tick={{ fill: "#647488", fontSize: 11 }}
                tickFormatter={(val) => `$${val.toFixed(0).replace(/\B(?=(\d{3})+(?!\d))/g, ",")}`}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                labelFormatter={(label: React.ReactNode): React.ReactNode => String(label)}
                formatter={
                  (
                    value: unknown,
                    _name: unknown,
                    _item: unknown,
                    _index: number,
                    _payload: unknown,
                  ): React.ReactNode => formatCurrency(Number(value))
                }
                contentStyle={{
                  borderRadius: 8,
                  border: "1px solid hsl(var(--border))",
                  backgroundColor: "hsl(var(--card))",
                  color: "hsl(var(--card-foreground))",
                }}
                cursor={{ fill: "transparent" }}
              />
              <Legend
                verticalAlign="top"
                align="right"
                height={36}
                content={() => (
                  <div className="flex items-center justify-end gap-4 text-xs">
                    <span className="flex items-center gap-1.5">
                      <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: CURRENT_COLOR }} />
                      Current
                    </span>
                    <span className="flex items-center gap-1.5">
                      <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: OPTIMIZED_COLOR }} />
                      Optimized
                    </span>
                  </div>
                )}
              />
              <LabelList
                dataKey="value"
                position="right"
                offset={8}
                formatter={(label: RenderableText): string =>
                  formatCurrency(typeof label === "number" ? label : Number(label as number | string) || 0)
                }
                fill="#334155"
                fontSize={12}
                fontWeight={600}
              />
              <Bar dataKey="value" name="Monthly cost" radius={[0, 6, 6, 0]} barSize={32}>
                {chartData.map((entry) => (
                  <Cell key={entry.name} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}
