"use client";

import { useState } from "react";
import { ChevronRight, ChevronDown } from "lucide-react";
import {
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
  TableCaption,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  CardDescription,
} from "@/components/ui/card";
import type { OptimizeResponse, WorkloadItem } from "@/types/workload";
import { formatCurrency } from "@/services/api";

const taskTypeLabels: Record<string, string> = {
  chat: "Chat",
  classification: "Classification / Extraction",
  summarization: "Summarisation",
  code_generation: "Code Generation",
  rag_qa: "RAG / Q&A",
  agentic: "Agentic / Multi-step",
};

interface WorkloadComparisonProps {
  results: OptimizeResponse;
  workloads: WorkloadItem[];
}

export function WorkloadComparison({
  results,
  workloads,
}: WorkloadComparisonProps) {
  const [expandedRow, setExpandedRow] = useState<number | null>(null);

  const workloadsWithSavings = results.workload_results.filter(
    (w) => w.monthly_savings > 0
  );

  const isMobile = typeof window !== "undefined" && window.innerWidth < 768;

  return (
    <div className="space-y-6">
      {/* Summary Section */}
      <Card>
        <CardHeader>
          <CardTitle>Workload Comparison Summary</CardTitle>
          <CardDescription>
            Overview of all submitted workloads and their optimization potential.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 md:grid-cols-3">
          <div className="bg-muted/50 rounded-lg p-4">
            <p className="text-xs text-muted-foreground mb-1">
              Workloads Analyzed
            </p>
            <p className="text-xl font-bold">{results.workload_results.length}</p>
          </div>
          <div className="bg-muted/50 rounded-lg p-4">
            <p className="text-xs text-muted-foreground mb-1">
              With Potential Savings
            </p>
            <p className="text-xl font-bold text-green-600">
              {workloadsWithSavings.length}
            </p>
          </div>
          <div className="bg-muted/50 rounded-lg p-4">
            <p className="text-xs text-muted-foreground mb-1">
              Total Monthly Savings
            </p>
            <p className="text-xl font-bold text-green-600">
              {formatCurrency(results.monthly_savings)}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Comparison Table */}
      <Card>
        <CardHeader>
          <CardTitle>Per-Workload Comparison</CardTitle>
          <CardDescription>
            Each row shows current vs. recommended configuration for one workload.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-hidden">
            <Table>
              <TableCaption>
                Workload-by-workload cost comparison
              </TableCaption>
              <TableHeader>
                <TableRow>
                  <TableHead>Workload</TableHead>
                  <TableHead className="text-center">Task Type</TableHead>
                  <TableHead>Current Model</TableHead>
                  <TableHead className="text-right">Current Cost</TableHead>
                  <TableHead className="text-right">Optimized Cost</TableHead>
                  <TableHead className="text-right">Monthly Savings</TableHead>
                  <TableHead className="text-right">Savings %</TableHead>
                  {isMobile ? null : <TableHead className="text-center">Details</TableHead>}
                </TableRow>
              </TableHeader>
              <TableBody>
                {results.workload_results.map((wr, i) => {
                  const workload = workloads[i];
                  const savingsPercentage =
                    Number(wr.current_cost.total_monthly_cost) > 0
                      ? (Number(wr.monthly_savings) / Number(wr.current_cost.total_monthly_cost)) *
                        100
                      : 0;
                  const hasSavings = wr.monthly_savings > 0;
                  const isExpanded = expandedRow === i;

                  return (
                    <>
                      <TableRow
                        key={i}
                        className={isExpanded ? "bg-muted/30" : ""}
                      >
                        <TableCell className="font-medium">
                          Workload #{i + 1}
                        </TableCell>
                        <TableCell className="text-center text-sm">
                          {taskTypeLabels[workload?.task_type] || wr.current_model}
                        </TableCell>
                        <TableCell className="font-mono text-sm">
                          {wr.current_model}
                        </TableCell>
                        <TableCell className="text-right font-mono">
                          {formatCurrency(
                            wr.current_cost.total_monthly_cost
                          )}
                        </TableCell>
                        <TableCell className="text-right font-mono">
                          {formatCurrency(
                            wr.recommended_cost.total_monthly_cost
                          )}
                        </TableCell>
                        <TableCell className={`text-right font-mono font-semibold ${hasSavings ? "text-green-600" : "text-muted-foreground"}`}>
                          {formatCurrency(wr.monthly_savings)}
                        </TableCell>
                        <TableCell className="text-right font-mono text-sm">
                          {wr.current_cost.total_monthly_cost > 0
                            ? `${savingsPercentage.toFixed(1)}%`
                            : "—"}
                        </TableCell>
                        {!isMobile && (
                          <TableCell className="text-center">
                            <button
                              onClick={() =>
                                setExpandedRow(
                                  expandedRow === i ? null : i
                                )}
                              className="text-sm text-muted-foreground hover:text-foreground"
                            >
                              {isExpanded ? (
                                <ChevronDown className="h-4 w-4" />
                              ) : (
                                <ChevronRight className="h-4 w-4" />
                              )}
                            </button>
                          </TableCell>
                        )}
                      </TableRow>
                      {isExpanded && workload && (
                        <TableRow>
                          <TableCell colSpan={8}>
                            <div className="p-4 bg-muted/30 rounded-lg border border-border">
                              <div className="grid gap-3 md:grid-cols-4">
                                <div>
                                  <p className="text-xs text-muted-foreground mb-1">
                                    Monthly Requests
                                  </p>
                                  <p className="font-medium">
                                    {workload.monthly_requests.toLocaleString()}
                                  </p>
                                </div>
                                <div>
                                  <p className="text-xs text-muted-foreground mb-1">
                                    Avg Input Tokens
                                  </p>
                                  <p className="font-medium">
                                    {workload.average_input_tokens.toLocaleString()}
                                  </p>
                                </div>
                                <div>
                                  <p className="text-xs text-muted-foreground mb-1">
                                    Avg Output Tokens
                                  </p>
                                  <p className="font-medium">
                                    {workload.average_output_tokens.toLocaleString()}
                                  </p>
                                </div>
                                <div>
                                  <p className="text-xs text-muted-foreground mb-1">
                                    Quality Requirement
                                  </p>
                                  <p className="font-medium text-sm capitalize">
                                    {workload.quality_requirement.replace(/_/g, " ")}
                                  </p>
                                </div>
                              </div>
                              <div className="mt-4 flex items-center gap-4">
                                <span className="text-xs font-medium text-muted-foreground">
                                  Recommended:
                                </span>
                                <Badge variant="secondary" className="text-sm">
                                  {wr.recommended_model}
                                </Badge>
                                <span className="text-xs font-medium text-muted-foreground">
                                  Reason:
                                </span>
                                <span className="text-xs text-muted-foreground max-w-[60%]">
                                  {wr.recommendation_reason}
                                </span>
                              </div>
                            </div>
                          </TableCell>
                        </TableRow>
                      )}
                    </>
                  )}
                )}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
