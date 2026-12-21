"use client";

import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { formatCurrency } from "@/services/api";
import type { OptimizeResponse } from "@/types/workload";
import { Calendar, ArrowRight } from "lucide-react";

interface MeterlineConsultationOfferProps {
  results: OptimizeResponse;
}

export function MeterlineConsultationOffer({ results }: MeterlineConsultationOfferProps) {
  const monthlySavings = Number(results.monthly_savings);
  const annualSavings = Number(results.annual_savings);

  if (monthlySavings <= 1000) return null;

  const consultationUrl =
    process.env.NEXT_PUBLIC_METERLINE_CONSULTATION_URL ||
    "https://tokenwise.example/consultation";

  return (
    <Card className="border-amber-200 bg-amber-50">
      <CardHeader className="flex flex-row items-center space-between py-3">
        <CardTitle className="flex items-center gap-2 text-amber-900">
          <Calendar className="h-5 w-5 text-amber-600" />
          High-Savings Consultation Offer
        </CardTitle>
        <CardDescription className="text-xs text-amber-700 font-medium">
          Save {formatCurrency(annualSavings)}/year
        </CardDescription>
      </CardHeader>
      <CardContent className="py-4">
        <p className="text-sm text-amber-800 mb-4">
          Your optimization identifies <strong>{formatCurrency(monthlySavings)}/month</strong> in
          potential savings. Since your estimated savings exceed ${formatCurrency(1000)}/month,
          you qualify for a dedicated cost-optimization consultation.
        </p>
        <div className="space-y-3">
          <p className="text-sm text-amber-800">
            A Meterline cost specialist will review your workload results and help you:
          </p>
          <ul className="list-disc list-inside text-sm text-amber-800 space-y-1 ml-4">
            <li>Validate recommended model substitutions</li>
            <li>Assess batch processing and committed-capacity eligibility</li>
            <li>Build a migration plan with zero-downtime rollout</li>
          </ul>
          <Button
            asChild
            className="w-full bg-amber-600 hover:bg-amber-700 text-amber-50 flex items-center justify-center gap-2"
          >
            <a href={consultationUrl} target="_blank" rel="noopener noreferrer">
              <ArrowRight className="h-4 w-4" />
              Request Meterline Consultation
            </a>
          </Button>
          <p className="text-xs text-amber-600 text-center">
            Consultation scheduling is configured via{" "}
            <code className="bg-amber-100 px-1 py-0.5 rounded">NEXT_PUBLIC_METERLINE_CONSULTATION_URL</code>.
            Set this environment variable to point to your booking page.
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
