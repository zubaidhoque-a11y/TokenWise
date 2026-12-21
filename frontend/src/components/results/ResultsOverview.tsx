"use client";

import { DollarSign, TrendingDown, Clock } from "lucide-react";
import { ResultsStatCard } from "@/components/results/ResultsStatCard";
import type { OptimizeResponse } from "@/types/workload";
import { formatCurrency } from "@/services/api";

interface ResultsOverviewProps {
  results: OptimizeResponse;
}

export function ResultsOverview({ results }: ResultsOverviewProps) {
  const currentCost = Number(results.current_monthly_total);
  const optimizedCost = Number(results.recommended_monthly_total);
  const monthlySavings = Number(results.monthly_savings);
  const annualSavings = Number(results.annual_savings);
  const savingsPercentage =
    currentCost > 0 ? (monthlySavings / currentCost) * 100 : 0;

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      <ResultsStatCard
        title="Current Monthly Cost"
        value={formatCurrency(results.current_monthly_total)}
        subtitle={`${formatCurrency(currentCost * 12)}/year`}
        icon={DollarSign}
      />
      <ResultsStatCard
        title="Optimized Monthly Cost"
        value={formatCurrency(results.recommended_monthly_total)}
        subtitle={`${formatCurrency(optimizedCost * 12)}/year`}
        icon={TrendingDown}
        variant="success"
      />
      <ResultsStatCard
        title="Monthly Savings"
        value={formatCurrency(results.monthly_savings)}
        subtitle={
          currentCost > 0
            ? `${savingsPercentage.toFixed(1)}% reduction`
            : "—"
        }
        icon={TrendingDown}
        variant="success"
      />
      <ResultsStatCard
        title="Annual Savings"
        value={formatCurrency(annualSavings)}
        subtitle="Projected yearly savings"
        icon={Clock}
        variant="success"
      />
    </div>
  );
}
