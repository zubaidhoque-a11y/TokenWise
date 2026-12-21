"use client";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Alert, AlertDescription } from "@/components/ui/alert";
import type { OptimizeResponse, WorkloadItem } from "@/types/workload";
import { formatCurrency } from "@/services/api";

const providerLabels: Record<string, string> = {
  openai: "OpenAI",
  anthropic: "Anthropic",
  google: "Google Gemini",
  mistral: "Mistral AI",
  deepseek: "DeepSeek",
  groq: "Groq (Llama)",
};

const tierLabels: Record<string, string> = {
  frontier: "Frontier",
  mid: "Mid-tier",
  economical: "Economical",
};

interface AlternativeModelRecommendationsProps {
  results: OptimizeResponse;
  workloads: WorkloadItem[];
}

export function AlternativeModelRecommendations({
  results,
  workloads,
}: AlternativeModelRecommendationsProps) {
  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Alternative Model Recommendations</CardTitle>
          <CardDescription>
            Up to three quality-compatible alternatives per workload, ranked by
            cost efficiency while meeting your quality requirements.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {results.workload_results.map((wr, i) => {
            const workload = workloads[i];
            const alternatives = wr.alternative_models;

            if (!alternatives || alternatives.length === 0) {
              return (
                <div key={i} className="border-t py-4 pt-6 first:border-t-0">
                  <h4 className="font-medium mb-2">Workload #{i + 1}</h4>
                  <Alert variant="default">
                    <AlertDescription>
                      No compatible alternative models found for this workload's
                      quality requirement.
                    </AlertDescription>
                  </Alert>
                </div>
              );
            }

            return (
              <div key={i} className="border-t py-4 pt-6 first:border-t-0">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="font-medium">Workload #{i + 1}</h4>
                  <Badge variant="secondary" className="text-sm">
                    {providerLabels[workload?.provider_id] || workload?.provider_id ||
                      "Unknown"}
                  </Badge>
                </div>

                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Current Model</TableHead>
                      <TableHead className="text-right">Current Cost</TableHead>
                      <TableHead>Recommended Alternative</TableHead>
                      <TableHead className="text-right">Est. Model Cost (Before Additional Optimizations)</TableHead>
                      <TableHead className="text-right">Monthly Savings</TableHead>
                      <TableHead className="text-center">Tier</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {alternatives.map((alt, altIdx) => {
                      const currentCost = wr.current_cost.total_monthly_cost;
                      const altMonthlySavings =
                        currentCost - alt.monthly_cost;

                      return (
                        <TableRow key={altIdx}>
                          <TableCell className="font-mono text-sm">
                            {wr.current_model}
                          </TableCell>
                          <TableCell className="text-right font-mono text-sm">
                            {formatCurrency(currentCost)}
                          </TableCell>
                          <TableCell className="font-mono text-sm">
                            {providerLabels[alt.provider_id] ||
                              alt.provider_id}/{alt.model_id}
                          </TableCell>
                          <TableCell className="text-right font-mono text-sm">
                            {formatCurrency(alt.monthly_cost)}
                          </TableCell>
                          <TableCell
                            className={`text-right font-mono text-sm font-semibold ${
                              altMonthlySavings > 0
                                ? "text-green-600"
                                : "text-muted-foreground"
                            }`}
                          >
                            {formatCurrency(altMonthlySavings)}
                          </TableCell>
                          <TableCell className="text-center text-xs">
                            <Badge
                              variant="outline"
                              className={`text-xs ${
                                alt.tier === "frontier"
                                  ? "text-purple-600 border-purple-200"
                                  : alt.tier === "mid"
                                    ? "text-blue-600 border-blue-200"
                                    : "text-green-600 border-green-200"
                              }`}
                            >
                              {tierLabels[alt.tier] || alt.tier}
                            </Badge>
                          </TableCell>
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>

                <div className="mt-3 space-y-1">
                  <p className="text-xs font-medium text-muted-foreground mb-1">
                    Trade-offs:
                  </p>
                  <ul className="text-sm text-muted-foreground space-y-1">
                    {alternatives[0]?.tradeoffs?.map((t, ti) => (
                      <li key={ti} className="flex items-start gap-1">
                        <span className="text-muted-foreground">•</span>
                        <span>{t}</span>
                      </li>
                    ))}
                  </ul>
                  <p className="text-xs text-muted-foreground mt-3 italic">
                    The "Est. Model Cost" above reflects baseline pricing for the
                    alternative model before additional optimization strategies
                    (routing, caching, batch, committed capacity) are applied.
                    The final optimized workload cost shown on the dashboard may
                    differ because those strategies are applied on top of model
                    substitution.
                  </p>
                </div>
              </div>
            );
          })}
        </CardContent>
      </Card>
    </div>
  );
}
