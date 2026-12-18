// Analyze Page - Main workload analysis page
"use client";

import { useState, useEffect } from "react";
import { ArrowLeft, BarChart3, Trash2, RefreshCw } from "lucide-react";
import { Link } from "react-router-dom";
import { WorkloadForm } from "@/components/analyze/WorkloadForm";
import { OptimizationResults } from "@/components/analyze/OptimizationResults";
import { useWorkloadPersistence } from "@/hooks/useWorkloadPersistence";
import { fetchModels, optimizeWorkload } from "@/services/api";
import type { ModelInfo, WorkloadItem, OptimizeResponse } from "@/types/workload";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { Alert, AlertDescription } from "@/components/ui/alert";

export function AnalyzePage() {
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [isLoadingModels, setIsLoadingModels] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [results, setResults] = useState<OptimizeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    workloads,
    isLoaded,
    clearAllWorkloads,
    clearStorage,
  } = useWorkloadPersistence();

  // Fetch models on mount
  useEffect(() => {
    fetchModels()
      .then(setModels)
      .catch((err) => setError(`Failed to load models: ${err.message}`))
      .finally(() => setIsLoadingModels(false));
  }, []);

  const handleSubmit = async (workloadData: WorkloadItem[]) => {
    setIsSubmitting(true);
    setError(null);
    try {
      const response = await optimizeWorkload({ workloads: workloadData });
      setResults(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Optimization failed");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleNewAnalysis = () => {
    setResults(null);
    setError(null);
  };

  const handleClearAll = () => {
    if (window.confirm("Are you sure you want to clear all workloads and saved data?")) {
      clearAllWorkloads();
      clearStorage();
      setResults(null);
    }
  };

  if (!isLoaded) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="animate-pulse text-muted-foreground">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <nav className="fixed top-0 w-full z-50 border-b border-border/60 bg-background/80 backdrop-blur-md">
        <div className="flex items-center justify-between px-6 py-4">
          <div className="flex items-center gap-4">
            <Link to="/" className="flex items-center gap-2">
              <ArrowLeft className="h-5 w-5 text-muted-foreground hover:text-foreground transition-colors" />
              <span className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
                Back to Home
              </span>
            </Link>
            <div className="h-6 w-px bg-border" />
            <Link to="/analyze" className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                <BarChart3 className="h-5 w-5" />
              </div>
              <span className="text-xl font-bold tracking-tight">TokenWise</span>
            </Link>
          </div>
          <div className="flex items-center gap-4">
            <Button variant="outline" size="sm" asChild>
              <Link to="/login">Log in</Link>
            </Button>
          </div>
        </div>
      </nav>

      <main className="pt-24 pb-12 px-6">
        <div className="mx-auto max-w-6xl space-y-8">
          {/* Header */}
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Analyze Your AI Costs</h1>
            <p className="mt-2 text-muted-foreground">
              Enter your LLM workload details to calculate current costs and discover optimization opportunities.
            </p>
          </div>

          {/* Error Alert */}
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {/* Model Loading State */}
          {isLoadingModels && (
            <Card>
              <CardContent className="py-8 text-center">
                <div className="flex items-center justify-center gap-2 text-muted-foreground">
                  <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  <span>Loading model catalog...</span>
                </div>
              </CardContent>
            </Card>
          )}

          {!isLoadingModels && (
            <>
              {/* Workload Form */}
              <Card>
                <CardHeader>
                  <CardTitle>Workload Input</CardTitle>
                  <CardDescription>
                    Add one or more workload lines. Each line represents a model you're currently using.
                    Your data is saved locally and persists across page reloads.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <WorkloadForm
                    models={models}
                    onSubmit={handleSubmit}
                    isSubmitting={isSubmitting}
                  />
                  {workloads.length > 0 && (
                    <div className="mt-4 flex items-center gap-4">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={handleClearAll}
                        disabled={isSubmitting}
                      >
                        <Trash2 className="mr-2 h-4 w-4" />
                        Clear All
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => {}}
                        disabled={isSubmitting}
                      >
                        <RefreshCw className="mr-2 h-4 w-4" />
                        Reset to Defaults
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Results */}
              {results && (
                <OptimizationResults
                  results={results}
                  onNewAnalysis={handleNewAnalysis}
                />
              )}
            </>
          )}
        </div>
      </main>
    </div>
  );
}
