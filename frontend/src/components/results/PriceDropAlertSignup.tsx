"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { Bell, AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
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
import { submitPriceDropAlert, formatCurrency } from "@/services/api";
import type { OptimizeResponse } from "@/types/workload";

const alertSchema = z.object({
  email: z.string().email("Please enter a valid email address"),
});

type AlertForm = z.infer<typeof alertSchema>;

interface PriceDropAlertSignupProps {
  results: OptimizeResponse;
}

export function PriceDropAlertSignup({ results }: PriceDropAlertSignupProps) {
  const [status, setStatus] = useState<"idle" | "saving" | "success" | "error">("idle");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const form = useForm<AlertForm>({
    mode: "onBlur",
    resolver: zodResolver(alertSchema),
    defaultValues: { email: "" },
  });

  const monthlySavings = Number(results.monthly_savings);
  const isCostEfficient = monthlySavings <= 0;

  if (monthlySavings >= 50 && !isCostEfficient) return null;

  const handleSubmitAlert = async (values: AlertForm) => {
    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      await submitPriceDropAlert({
        email: values.email,
        report_id: null,
        monthly_savings: monthlySavings,
      });
      setStatus("success");
      form.reset();
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      setStatus("error");
      setErrorMessage(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const renderSavedState = () => (
    <div className="space-y-4">
      <div className="flex items-center gap-3 p-3 bg-blue-50 border border-blue-100 rounded-lg">
        <CheckCircle2 className="h-5 w-5 text-blue-600" />
        <div>
          <h4 className="font-semibold text-blue-900">Alert signup saved</h4>
          <p className="text-sm text-blue-800">
            We&apos;ll notify you if pricing changes could unlock additional savings for your
            workloads.
          </p>
        </div>
      </div>
    </div>
  );

  const renderIdleState = () => (
    <div className="space-y-4">
      {isCostEfficient ? (
        <div className="bg-blue-50 border border-blue-100 rounded-lg p-4">
          <h4 className="font-semibold text-blue-900 mb-2">
            Already cost-efficient
          </h4>
          <p className="text-sm text-blue-800">
            Your current configuration is already optimized. We&apos;ll notify you if provider
            pricing changes create new savings opportunities.
          </p>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">
          Your estimated savings are{" "}
          <span className="font-semibold text-amber-600">
            {formatCurrency(monthlySavings)}/month
          </span>{" "}
          ({monthlySavings < 50 ? "under $50" : ""}). Sign up to be alerted if pricing changes
          could improve your savings further.
        </p>
      )}

      <form onSubmit={form.handleSubmit(handleSubmitAlert)}>
        <div className="space-y-2">
          <Label htmlFor="alert-email">Email Address</Label>
          <Input
            id="alert-email"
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
              Signing up...
            </>
          ) : (
            <>
              <Bell className="mr-2 h-4 w-4" />
              Notify Me of Price Drops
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

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Bell className="h-5 w-5" />
          Price-Drop Alerts
        </CardTitle>
        <CardDescription>
          Get notified when provider pricing changes could unlock more savings for your workloads.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {status === "success" ? renderSavedState() : renderIdleState()}
      </CardContent>
    </Card>
  );
}
