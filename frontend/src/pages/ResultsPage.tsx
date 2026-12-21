"use client";

import { useEffect, useState } from "react";
import { useLocation, Link } from "react-router-dom";
import { Loader2, ArrowLeft, AlertCircle } from "lucide-react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import type { OptimizeResponse, WorkloadItem } from "@/types/workload";
import { ResultsHeader } from "@/components/results/ResultsHeader";
import { ResultsOverview } from "@/components/results/ResultsOverview";
import { WorkloadSummary } from "@/components/results/WorkloadSummary";
import { WorkloadComparison } from "@/components/results/WorkloadComparison";
import { AlternativeModelRecommendations } from "@/components/results/AlternativeModelRecommendations";
import { OptimizationBreakdown } from "@/components/results/OptimizationBreakdown";
import { CostComparisonChart } from "@/components/results/CostComparisonChart";
import { OptimizationExplanations } from "@/components/results/OptimizationExplanations";
import { LeadCapture } from "@/components/results/LeadCapture";
import { MeterlineConsultationOffer } from "@/components/results/MeterlineConsultationOffer";
import { PriceDropAlertSignup } from "@/components/results/PriceDropAlertSignup";
import { ResultsEmptyState } from "@/components/results/ResultsEmptyState";

interface ResultsRouteState {
  results: OptimizeResponse;
  workloads: WorkloadItem[];
}

function isValidResultsData(results: OptimizeResponse | null | undefined): results is OptimizeResponse {
  if (!results) return false;
  // Monetary values may be strings (Pydantic serializes Decimal as string) or numbers
  const isMonetaryValue = (v: number | string | null | undefined): v is number | string =>
    v !== null && v !== undefined && !isNaN(Number(v));
  if (!isMonetaryValue(results.current_monthly_total)) return false;
  if (!isMonetaryValue(results.recommended_monthly_total)) return false;
  if (!isMonetaryValue(results.monthly_savings)) return false;
  if (!isMonetaryValue(results.annual_savings)) return false;
  if (!Array.isArray(results.workload_results)) return false;
  return true;
}

export function ResultsPage() {
  const location = useLocation();
  const routeState = location.state as ResultsRouteState | undefined;

  const [results, setResults] = useState<OptimizeResponse | null>(null);
  const [workloads, setWorkloads] = useState<WorkloadItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeSection, setActiveSection] = useState("overview");

  useEffect(() => {
    // Try route state first (navigation from /analyze)
    if (routeState?.results && routeState.workloads) {
      setResults(routeState.results);
      setWorkloads(routeState.workloads);
      try {
        sessionStorage.setItem(
          "tokenwise:results",
          JSON.stringify({ results: routeState.results, workloads: routeState.workloads }),
        );
      } catch {
        // sessionStorage may be unavailable in private mode
      }
      setIsLoading(false);
      return;
    }

    // Fall back to sessionStorage (page refresh)
    try {
      const stored = sessionStorage.getItem("tokenwise:results");
      if (stored) {
        const parsed = JSON.parse(stored);
        if (parsed.results && parsed.workloads) {
          setResults(parsed.results);
          setWorkloads(parsed.workloads);
          setIsLoading(false);
          return;
        }
      }
    } catch {
      // Ignore parse errors
    }

    // No results available
    setIsLoading(false);
  }, [routeState]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="flex flex-col items-center gap-4 text-muted-foreground">
          <Loader2 className="h-6 w-6 animate-spin" />
          <p>Loading results...</p>
        </div>
      </div>
    );
  }

  if (!results || workloads.length === 0) {
    return <ResultsEmptyState />;
  }

  if (!isValidResultsData(results)) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center p-4">
        <Card className="max-w-md w-full">
          <CardHeader>
            <div className="flex items-center gap-2">
              <AlertCircle className="h-5 w-5 text-destructive" />
              <CardTitle>Invalid Results Data</CardTitle>
            </div>
            <CardDescription>
              The optimization results could not be displayed because the data is
              incomplete. Please return to the analysis page and try again.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Button onClick={() => (window.location.href = "/analyze")}>
              Go to Analysis
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <nav className="fixed top-0 w-full z-50 border-b border-border/60 bg-background/80 backdrop-blur-md">
        <div className="flex items-center justify-between px-6 py-4">
          <div className="flex items-center gap-4">
            <Button asChild variant="outline" size="sm">
              <Link to="/analyze">
                <ArrowLeft className="mr-2 h-4 w-4" />
                Back to Analysis
              </Link>
            </Button>
          </div>
        </div>
      </nav>

      <main className="pt-24 pb-12 px-6">
        <div className="mx-auto max-w-6xl space-y-8">
          <ResultsHeader />

          {results && workloads.length > 0 && (
            <>
              {/* Conditional offers based on savings amount */}
              <div className="space-y-4">
                {Number(results.monthly_savings) > 1000 && (
                  <MeterlineConsultationOffer results={results} />
                )}
                {Number(results.monthly_savings) < 50 && (
                  <PriceDropAlertSignup results={results} />
                )}
              </div>

              {/* Section A: Overview */}
              {activeSection === "overview" && (
                <Card>
                  <CardContent>
                    <ResultsOverview results={results} />
                    <CostComparisonChart results={results} />
                  </CardContent>
                </Card>
              )}

              {/* Section B: Workload Summary */}
              {activeSection === "summary" && (
                <Card>
                  <CardHeader>
                    <CardTitle>Workload Summary</CardTitle>
                    <CardDescription>
                      The workload configuration that was submitted for optimization.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <WorkloadSummary workloads={workloads} />
                  </CardContent>
                </Card>
              )}

              {/* Section C: Workload Comparison */}
              {activeSection === "comparison" && (
                <Card>
                  <CardHeader>
                    <CardTitle>Workload Comparison</CardTitle>
                    <CardDescription>
                      Per-workload cost comparison: current vs. optimized configuration.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <WorkloadComparison results={results} workloads={workloads} />
                  </CardContent>
                </Card>
              )}

              {/* Section D: Alternative Model Recommendations */}
              {activeSection === "alternatives" && (
                <Card>
                  <CardHeader>
                    <CardTitle>Alternative Model Recommendations</CardTitle>
                    <CardDescription>
                      Quality-compatible alternative models per workload.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <AlternativeModelRecommendations
                      results={results}
                      workloads={workloads}
                    />
                  </CardContent>
                </Card>
              )}

              {/* Section E: Optimization Breakdown */}
              {activeSection === "breakdown" && (
                <Card>
                  <CardHeader>
                    <CardTitle>Optimization Breakdown</CardTitle>
                    <CardDescription>
                      How each optimization strategy contributes to your savings.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <OptimizationBreakdown results={results} workloads={workloads} />
                  </CardContent>
                </Card>
              )}

              {/* Section F: Explanations */}
              {activeSection === "explanations" && (
                <Card>
                  <CardHeader>
                    <CardTitle>Explanations</CardTitle>
                    <CardDescription>
                      Plain-English explanations of your optimization results.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <OptimizationExplanations
                      results={results}
                      workloads={workloads}
                    />
                  </CardContent>
                </Card>
              )}

              {/* Section G: Lead Capture */}
              {activeSection === "leads" && (
                <Card>
                  <CardHeader>
                    <CardTitle>Email Report</CardTitle>
                    <CardDescription>
                      Save your optimization report and receive it via email.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <LeadCapture results={results} workloads={workloads} />
                  </CardContent>
                </Card>
              )}

              {/* Navigation tabs between sections */}
              <div className="flex flex-wrap gap-2">
                <Button
                  variant={activeSection === "overview" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setActiveSection("overview")}
                >
                  Overview
                </Button>
                <Button
                  variant={activeSection === "summary" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setActiveSection("summary")}
                >
                  Workload Summary
                </Button>
                <Button
                  variant={activeSection === "comparison" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setActiveSection("comparison")}
                >
                  Comparison
                </Button>
                <Button
                  variant={activeSection === "alternatives" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setActiveSection("alternatives")}
                >
                  Alternatives
                </Button>
                <Button
                  variant={activeSection === "breakdown" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setActiveSection("breakdown")}
                >
                  Breakdown
                </Button>
                <Button
                  variant={activeSection === "explanations" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setActiveSection("explanations")}
                >
                  Explanations
                </Button>
                <Button
                  variant={activeSection === "leads" ? "default" : "outline"}
                  size="sm"
                  onClick={() => setActiveSection("leads")}
                >
                  Email Report
                </Button>
              </div>
            </>
          )}
        </div>
      </main>
    </div>
  );
}
