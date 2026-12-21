"use client";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
} from "@/components/ui/table";
import type { OptimizeResponse, WorkloadItem, WorkloadOptimizationResult } from "@/types/workload";
import { formatCurrency } from "@/services/api";
import { Info } from "lucide-react";

const STRATEGY_EXPLANATIONS: Record<string, string> = {
  "Model Substitution":
    "Switching to a compatible model that can complete your task at a lower estimated cost, while meeting your quality requirement.",
  "Prompt Caching":
    "Cached repeated prompt prefixes avoid paying the full input cost repeatedly when your selected model supports prompt caching. Assumes an 80% cache-read / 20% cache-write split — a modeling assumption, not a measured provider rate.",
  "Batch Processing":
    "Eligible requests processed asynchronously through supported batch APIs receive lower pricing on both input and output tokens. Batch pricing is not available for all providers.",
  "Model Routing":
    "A portion of your traffic is directed to a cheaper alternative model, while the rest stays on your primary recommended model. Traffic split is based on your quality requirement (30% for 'Good enough is fine', 50% for 'Cheapest that works') — a modeling assumption.",
  "Committed Capacity":
    "Eligible benefits from an assumed 20% committed-capacity discount applied as a flat reduction on the running cost after other strategies. This is a modeling assumption, not a verified provider discount. Actual committed-capacity discounts vary by provider and contract terms.",
};

const QUALITY_LABELS: Record<string, string> = {
  must_stay_frontier: "Must stay frontier (highest quality)",
  good_enough: "Good enough is fine",
  cheapest_that_works: "Cheapest that works",
};

const TIER_LABELS: Record<string, string> = {
  frontier: "Frontier",
  mid: "Mid-tier",
  economical: "Economical",
};

function qualityLabel(value: string): string {
  return QUALITY_LABELS[value] || value.replace(/_/g, " ");
}

function tierLabel(value: string): string {
  return TIER_LABELS[value] || value.charAt(0).toUpperCase() + value.slice(1);
}

interface OptimizationExplanationsProps {
  results: OptimizeResponse;
  workloads: WorkloadItem[];
}

export function OptimizationExplanations({
  results,
  workloads,
}: OptimizationExplanationsProps) {
  const currentCost = Number(results.current_monthly_total);
  const optimizedCost = Number(results.recommended_monthly_total);
  const monthlySavings = Number(results.monthly_savings);
  const annualSavings = Number(results.annual_savings);
  const savingsPct =
    currentCost > 0 ? (monthlySavings / currentCost) * 100 : 0;
  const hasMeaningfulSavings = monthlySavings > 0;

  const appliedStrategyNames = new Set<string>();
  results.workload_results.forEach((wr) => {
    wr.lever_breakdown.forEach((lever) => {
      if (lever.monthly_savings > 0) {
        appliedStrategyNames.add(lever.name);
      }
    });
  });

  const maxCostWorkload = results.workload_results.reduce<{ index: number; cost: number; wr: WorkloadOptimizationResult } | null>(
    (best, wr, i) => {
      const cost = Number(wr.current_cost.total_monthly_cost);
      if (best === null || cost > best.cost) {
        return { index: i, cost, wr };
      }
      return best;
    },
    null
  );

  const maxSavingsWorkload = results.workload_results.reduce<{ index: number; savings: number; wr: WorkloadOptimizationResult } | null>(
    (best, wr, i) => {
      const savings = Number(wr.monthly_savings);
      if (best === null || savings > best.savings) {
        return { index: i, savings, wr };
      }
      return best;
    },
    null
  );

  const hasZeroSavingsWorkload = results.workload_results.some(
    (wr) => Number(wr.monthly_savings) === 0
  );

  const maxCostWorkloadIndex = maxCostWorkload ? maxCostWorkload.index + 1 : 0;
  const maxCostWorkloadCost = maxCostWorkload ? maxCostWorkload.cost : 0;
  const maxCostWorkloadRecommendedModel = maxCostWorkload
    ? maxCostWorkload.wr.recommended_model
    : "";
  const maxCostWorkloadRecommendedCost = maxCostWorkload
    ? Number(maxCostWorkload.wr.recommended_cost.total_monthly_cost)
    : 0;

  const maxSavingsWorkloadIndex = maxSavingsWorkload
    ? maxSavingsWorkload.index + 1
    : 0;
  const maxSavingsWorkloadSavings = maxSavingsWorkload
    ? maxSavingsWorkload.savings
    : 0;
  const maxSavingsWorkloadReason = maxSavingsWorkload
    ? maxSavingsWorkload.wr.recommendation_reason
    : "";
  const hasBestSavings = maxSavingsWorkload !== null && maxSavingsWorkload.savings > 0;

  return (
    <div className="space-y-6">
      {/* A. Overall Optimization Explanation */}
      <Card>
        <CardHeader>
          <CardTitle>How Your Optimization Results Work</CardTitle>
          <CardDescription>
            A plain-English summary of what was analyzed and what was found.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <p className="text-sm">
              We analyzed <strong>{results.workload_results.length} workload</strong>{results.workload_results.length !== 1 ? "s" : ""}
              across your submitted configuration, using pricing from
              {results.pricing_sources.length} provider sources.
            </p>

            {hasMeaningfulSavings ? (
              <div className="bg-green-50 border border-green-100 rounded-lg p-4">
                <h4 className="font-semibold text-green-900 mb-2">
                  Meaningful savings identified
                </h4>
                <p className="text-sm text-green-800 mb-2">
                  Optimizing your workloads could reduce your monthly LLM spend from
                  <strong>{formatCurrency(currentCost)}</strong> to
                  <strong>{formatCurrency(optimizedCost)}</strong>, saving an estimated
                  <strong>{formatCurrency(monthlySavings)}/month</strong>
                  ({savingsPct.toFixed(1)}% reduction).
                </p>
                <p className="text-sm text-green-800">
                  That projects to <strong>{formatCurrency(annualSavings)}/year</strong>
                  in potential savings.
                </p>
              </div>
            ) : (
              <div className="bg-blue-50 border border-blue-100 rounded-lg p-4">
                <h4 className="font-semibold text-blue-900 mb-2">
                  Already cost-efficient
                </h4>
                <p className="text-sm text-blue-800">
                  Your current workload configuration already uses the most cost-effective
                  models available for your quality requirements. No additional savings
                  opportunities were identified at this time.
                </p>
              </div>
            )}

            <div className="space-y-2">
              <h5 className="font-semibold text-sm">What changes:</h5>
              <ul className="text-sm text-muted-foreground space-y-1 list-disc list-inside">
                {results.workload_results.map((wr) => {
                  const currentCost = Number(wr.current_cost.total_monthly_cost);
                  const recommendedCost = Number(wr.recommended_cost.total_monthly_cost);
                  const costDiff = currentCost - recommendedCost;
                  return (
                    <li key={wr.workload_index} className="mb-2">
                      Workload #{wr.workload_index + 1}:{" "}
                      <span className="font-mono text-xs">{wr.current_model}</span>
                      &rarr;
                      <span className="font-mono text-xs">{wr.recommended_model}</span>
                      {wr.current_model === wr.recommended_model
                        ? " (no change)"
                        : ""}
                      <br />
                      <span className="text-xs text-muted-foreground block mt-1">
                        Quality: {qualityLabel(workloads?.[wr.workload_index]?.quality_requirement || "")} •
                        Estimated cost: {formatCurrency(currentCost)} → {formatCurrency(recommendedCost)} ({formatCurrency(Math.abs(costDiff))})
                      </span>
                    </li>
                  );
                })}
              </ul>
            </div>

            <div className="space-y-2">
              <h5 className="font-semibold text-sm">Why these models:</h5>
              <p className="text-sm text-muted-foreground">
                {results.workload_results
                  .map((wr) => wr.recommendation_reason)
                  .join(" ")}
              </p>
              <p className="text-xs text-muted-foreground mt-2">
                Alternative model prices shown in the Alternatives section reflect
                baseline pricing before routing, caching, batch, and committed
                capacity strategies are applied. Final optimized costs may be
                lower because those strategies reduce cost further.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* B. Strategy Explanations */}
      <Card>
        <CardHeader>
          <CardTitle>Optimization Strategies Explained</CardTitle>
          <CardDescription>
            How each applied optimization strategy works to reduce your costs.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {appliedStrategyNames.size > 0 ? (
            <div className="space-y-3">
              {Array.from(appliedStrategyNames).map((name) => {
                const explanation = STRATEGY_EXPLANATIONS[name] || name;
                return (
                  <div key={name} className="flex items-start gap-3 p-3 bg-muted/50 rounded-lg border border-border/50">
                    <div className="flex-shrink-0 h-8 w-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600">
                      <Info className="h-5 w-5" />
                    </div>
                    <div>
                      <h4 className="font-medium text-sm">{name}</h4>
                      <p className="text-sm text-muted-foreground">
                        {explanation}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <Alert variant="default">
              <AlertDescription>
                No optimization strategies were applied to your workloads. This
                typically means your models are already at the cheapest
                quality-compatible tier, or the optimization levers are not
                supported by your selected models.
              </AlertDescription>
            </Alert>
          )}
        </CardContent>
      </Card>

      {/* C. Recommendation Explanations */}
      <Card>
        <CardHeader>
          <CardTitle>Alternative Model Recommendations</CardTitle>
          <CardDescription>
            Why alternative models were suggested and what to consider before switching.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {results.workload_results.map((wr) => {
              const alternatives = wr.alternative_models;
              if (!alternatives || alternatives.length === 0) {
                return null;
              }

              return (
                <div key={wr.workload_index} className="border-t pt-4 first:border-t-0">
                  <h5 className="font-medium text-sm mb-2">
                    Workload #{wr.workload_index + 1}
                  </h5>
                  <p className="text-sm text-muted-foreground mb-3">
                    {wr.recommendation_reason}
                  </p>
                  <div className="overflow-hidden">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Alternative</TableHead>
                          <TableHead className="text-right">Est. Model Cost (Baseline)</TableHead>
                          <TableHead className="text-right">Savings vs Current</TableHead>
                          <TableHead className="text-center">Tier</TableHead>
                          <TableHead>Considerations</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {alternatives.slice(0, 3).map((alt, idx) => {
                          const savings =
                            Number(wr.current_cost.total_monthly_cost) -
                            Number(alt.monthly_cost);
                          return (
                            <TableRow key={idx}>
                              <TableCell className="font-mono text-xs">
                                {alt.provider_id}/{alt.model_id}
                              </TableCell>
                              <TableCell className="text-right font-mono text-xs">
                                {formatCurrency(Number(alt.monthly_cost))}
                              </TableCell>
                              <TableCell className={`text-right font-mono text-xs font-semibold ${savings > 0 ? "text-green-600" : "text-muted-foreground"}`}>
                                {formatCurrency(savings)}
                              </TableCell>
                              <TableCell className="text-center text-xs">
                                <Badge variant="outline" className="text-xs">
                                  {tierLabel(alt.tier)}
                                </Badge>
                              </TableCell>
                              <TableCell className="text-xs text-muted-foreground max-w-[200px] truncate">
                                {alt.tradeoffs?.[0] || `Estimated cost based on ${tierLabel(alt.tier)} model pricing; final cost may differ with additional optimizations`}
                              </TableCell>
                            </TableRow>
                          );
                        })}
                      </TableBody>
                    </Table>
                  </div>
                  <p className="mt-2 text-xs text-muted-foreground">
                    Alternatives are filtered to meet your workload's quality requirement
                    and support the same task type. Trade-offs reflect differences in
                    provider, tier, and feature support compared to your recommended model.
                    "Est. Model Cost (Baseline)" reflects pricing before routing, caching,
                    batch, and committed capacity strategies are applied.
                  </p>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* D. Workload-Specific Insights */}
      <Card>
        <CardHeader>
          <CardTitle>Workload Insights</CardTitle>
          <CardDescription>
            Observations about individual workloads in your optimization results.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {maxCostWorkload && (
              <div className="p-4 bg-muted/50 rounded-lg border border-border/50">
                <h5 className="font-medium text-sm mb-1">Highest Cost Workload</h5>
                <p className="text-sm text-muted-foreground mb-2">
                  Workload {maxCostWorkloadIndex} accounts for the largest share of
                  your current monthly spend at{" "}
                  <strong>{formatCurrency(maxCostWorkloadCost)}</strong>.
                </p>
                <p className="text-sm">
                  Recommended:{" "}
                  <span className="font-mono text-xs">
                    {maxCostWorkloadRecommendedModel}
                  </span>{" "}
                  ({formatCurrency(maxCostWorkloadRecommendedCost)}/month)
                </p>
              </div>
            )}

            {hasBestSavings && (
              <div className="p-4 bg-green-50 rounded-lg border border-green-100/50">
                <h5 className="font-medium text-green-900 text-sm mb-1">
                  Best Savings Opportunity
                </h5>
                <p className="text-sm text-green-800 mb-2">
                  Workload {maxSavingsWorkloadIndex} offers the greatest potential
                  savings:{" "}
                  <strong className="font-semibold">
                    {formatCurrency(maxSavingsWorkloadSavings)}/month
                  </strong>
                </p>
                <p className="text-sm text-green-800">
                  {maxSavingsWorkloadReason}
                </p>
              </div>
            )}

            {hasZeroSavingsWorkload && (
              <div className="p-4 bg-blue-50 rounded-lg border border-blue-100/50">
                <h5 className="font-medium text-blue-900 text-sm mb-1">
                  Limited Optimization Opportunities
                </h5>
                <p className="text-sm text-blue-800">
                  Some of your workloads are already on the cheapest quality-compatible
                  model available, so no further savings can be identified for those
                  workloads without changing your quality requirements.
                </p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
