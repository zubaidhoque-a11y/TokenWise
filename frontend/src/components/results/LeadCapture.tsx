"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { Mail, AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { saveReport, submitLead, formatCurrency } from "@/services/api";
import type { OptimizeResponse, WorkloadItem } from "@/types/workload";

const leadSchema = z.object({
  email: z.string().email("Please enter a valid email address"),
});

type LeadForm = z.infer<typeof leadSchema>;

interface LeadCaptureProps {
  results: OptimizeResponse;
  workloads: WorkloadItem[];
}

export function LeadCapture({ results, workloads }: LeadCaptureProps) {
  const [status, setStatus] = useState<"idle" | "saving" | "success" | "error">("idle");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [reportId, setReportId] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const form = useForm<LeadForm>({
    mode: "onBlur",
    resolver: zodResolver(leadSchema),
    defaultValues: { email: "" },
  });

  const savingsPercentage =
    Number(results.current_monthly_total) > 0
      ? (Number(results.monthly_savings) / Number(results.current_monthly_total)) * 100
      : 0;

  const handleSaveReport = async () => {
    setStatus("saving");
    setErrorMessage(null);

    try {
      const savedReport = await saveReport({
        title: `AI Cost Optimization Report - ${new Date().toISOString().slice(0, 10)}`,
        workload_input: {
          workloads: workloads.map((w) => ({
            provider_id: w.provider_id,
            model_id: w.model_id,
            monthly_requests: w.monthly_requests,
            average_input_tokens: w.average_input_tokens,
            average_output_tokens: w.average_output_tokens,
            task_type: w.task_type,
            quality_requirement: w.quality_requirement,
            repeated_prefix_share: w.repeated_prefix_share,
            batch_eligible_share: w.batch_eligible_share,
          })),
        },
        optimization_results: {
          current_monthly_total: results.current_monthly_total,
          recommended_monthly_total: results.recommended_monthly_total,
          monthly_savings: results.monthly_savings,
          annual_savings: results.annual_savings,
          workload_results: results.workload_results,
          assumptions: results.assumptions,
          pricing_sources: results.pricing_sources,
        },
        current_monthly_cost: results.current_monthly_total,
        optimized_monthly_cost: results.recommended_monthly_total,
        monthly_savings: results.monthly_savings,
        annual_savings: results.annual_savings,
        savings_percentage: savingsPercentage,
      });

      setReportId(savedReport.id);
      setStatus("success");
    } catch (err) {
      const message = err instanceof Error ? err.message : "An unexpected error occurred";
      setStatus("error");
      setErrorMessage(message);
    }
  };

  const handleSubmitLead = async (values: LeadForm) => {
    if (!reportId) return;
    setIsSubmitting(true);
    try {
      await submitLead({
        email: values.email,
        report_id: reportId,
      });
      setStatus("success");
      form.reset();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to send lead";
      setErrorMessage(message);
      setStatus("error");
    } finally {
      setIsSubmitting(false);
    }
  };

  const renderSavedState = () => (
    <div className="space-y-4">
      <div className="flex items-center gap-3 p-3 bg-green-50 border border-green-100 rounded-lg">
        <CheckCircle2 className="h-5 w-5 text-green-600" />
        <div>
          <h4 className="font-semibold text-green-900">Report saved successfully</h4>
          <p className="text-sm text-green-800">
            Your optimization report has been saved. Enter your email below to receive it.
          </p>
        </div>
      </div>

      <form onSubmit={form.handleSubmit(handleSubmitLead)}>
        <div className="space-y-2">
          <Label htmlFor="lead-email">Email Address</Label>
          <Input
            id="lead-email"
            type="email"
            placeholder="you@company.com"
            {...form.register("email")}
            disabled={isSubmitting}
          />
          {form.formState.errors.email && (
            <p className="text-sm text-destructive">
              {form.formState.errors.email.message}
            </p>
          )}
        </div>
        <Button
          type="submit"
          disabled={isSubmitting || !form.formState.isValid}
          className="w-full"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Sending...
            </>
          ) : (
            <>
              <Mail className="mr-2 h-4 w-4" />
              Email Me My Report
            </>
          )}
        </Button>
      </form>

      {errorMessage && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{errorMessage}</AlertDescription>
        </Alert>
      )}
    </div>
  );

  const renderIdleState = () => (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Your optimization results show potential savings of{" "}
        <span className="font-semibold text-green-600">
          {formatCurrency(results.monthly_savings)}/month
        </span>{" "}
        ({results.current_monthly_total > 0
          ? ((results.monthly_savings / results.current_monthly_total) * 100).toFixed(1) + "%"
          : "0"}%
        reduction).
      </p>

      <div className="flex flex-col sm:flex-row gap-3">
        <Button
          onClick={handleSaveReport}
          disabled={status === "saving"}
          className="flex-1"
        >
          {status === "saving" ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Saving...
            </>
          ) : (
            "Save Report"
          )}
        </Button>
        <Button
          onClick={() => {
            form.reset();
            setErrorMessage(null);
            setStatus("idle");
          }}
          variant="outline"
          disabled={status === "saving"}
          className="flex-1"
        >
          Clear
        </Button>
      </div>

      {reportId && (
        <div className="pt-4 border-t border-border">
          <p className="text-sm text-muted-foreground">
            Report saved. Enter your email to receive it:
          </p>
          <form onSubmit={form.handleSubmit(handleSubmitLead)}>
            <div className="space-y-2 mt-3">
              <Label htmlFor="lead-email">Email Address</Label>
              <Input
                id="lead-email"
                type="email"
                placeholder="you@company.com"
                {...form.register("email")}
                disabled={isSubmitting}
              />
              {form.formState.errors.email && (
                <p className="text-sm text-destructive">
                  {form.formState.errors.email.message}
                </p>
              )}
            </div>
            <Button
              type="submit"
              disabled={isSubmitting || !form.formState.isValid}
              className="w-full"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Sending...
                </>
              ) : (
                <>
                  <Mail className="mr-2 h-4 w-4" />
                  Email Me My Report
                </>
              )}
            </Button>
          </form>
        </div>
      )}

      {errorMessage && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{errorMessage}</AlertDescription>
        </Alert>
      )}
    </div>
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Mail className="h-5 w-5" />
          Get Your AI Cost Optimization Report
        </CardTitle>
        <CardDescription>
          Receive your optimization summary and recommendations directly in your inbox.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {status === "success" ? renderSavedState() : renderIdleState()}
      </CardContent>
    </Card>
  );
}
