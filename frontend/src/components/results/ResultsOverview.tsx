"use client";

import { DollarSign, TrendingDown, Clock } from "lucide-react";
import { ResultsStatCard } from "@/components/results/ResultsStatCard";
import type { OptimizeResponse } from "@/types/workload";
import { formatCurrency } from "@/services/api";

interface ResultsOverviewProps {
  results: OptimizeResponse;
}

export function ResultsOverview({ results }: ResultsOverviewProps) {
  const savingsPercentage =
    results.current_monthly_total > 0
      ? (results.monthly_savings / results.current_monthly_total) * 100
      : 0;

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      <ResultsStatCard
        title="Current Monthly Cost"
        value={formatCurrency(results.current_monthly_total)}
        subtitle={`${formatCurrency(results.current_monthly_total * 12)}/year`}
        icon={DollarSign}
      />
      <ResultsStatCard
        title="Optimized Monthly Cost"
        value={formatCurrency(results.recommended_monthly_total)}
        subtitle={`${formatCurrency(results.recommended_monthly_total * 12)}/year`}
        icon={TrendingDown}
        variant="success"
      />
      <ResultsStatCard
        title="Monthly Savings"
        value={formatCurrency(results.monthly_savings)}
        subtitle={
          results.current_monthly_total > 0
            ? `${savingsPercentage.toFixed(1)}% reduction`
            : "—"
        }
        icon={TrendingDown}
        variant="success"
      />
      <ResultsStatCard
        title="Annual Savings"
        value={formatCurrency(results.annual_savings)}
        subtitle="Projected yearly savings"
        icon={Clock}
        variant="success"
      />
    </div>
  );
}
