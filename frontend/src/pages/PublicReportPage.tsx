"use client"

import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert, AlertTitle, AlertDescription } from "@/components/ui/alert";
import type { PublicReportResponse } from "@/types/workload";
import { getPublicReport } from "@/services/api";
import { formatCurrency } from "@/services/api";

interface PublicReportPageProps {
  token?: string;
}

export function PublicReportPage({ token: propToken }: PublicReportPageProps) {
  const { token: urlToken } = useParams<{ token: string }>();
  const token = propToken ?? urlToken ?? "";
  const [report, setReport] = useState<PublicReportResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function fetchReport() {
      try {
        setIsLoading(true);
        setError(null);
        setNotFound(false);
        const data = await getPublicReport(token);
        if (!cancelled) {
          setReport(data);
          setIsLoading(false);
        }
      } catch (err) {
        if (cancelled) return;
        setIsLoading(false);
        if ((err as Error).message.includes("404")) {
          setNotFound(true);
        } else {
          setError((err as Error).message || "Failed to load report");
        }
      }
    }

    fetchReport();
    return () => {
      cancelled = true;
    };
  }, [token]);

  // Set document metadata for browser users (progressive enhancement;
  // social crawlers read server-rendered OG tags from the backend share page)
  useEffect(() => {
    if (!report) return;

    const savingsPercentage = report.savings_percentage ?? 0;
    const description = `Save ${formatCurrency(report.monthly_savings)}/mo (${savingsPercentage}%) on AI costs with TokenWise.`;
    const imageUrl = `${window.location.origin}/share/${token}/image`;
    const pageUrl = `${window.location.origin}/shared/${token}`;

    document.title = `${report.title} | TokenWise`;

    const setMeta = (name: string, content: string, property?: boolean) => {
      const attr = property ? "property" : "name";
      let el = document.querySelector(`meta[${attr}="${name}"]`);
      if (!el) {
        el = document.createElement("meta");
        el.setAttribute(attr, name);
        document.head.appendChild(el);
      }
      el.setAttribute("content", content);
    };

    setMeta("og:type", "website", true);
    setMeta("og:url", pageUrl, true);
    setMeta("og:title", report.title, true);
    setMeta("og:description", description, true);
    setMeta("og:image", imageUrl, true);
    setMeta("twitter:card", "summary_large_image");
    setMeta("twitter:title", report.title);
    setMeta("twitter:description", description);
    setMeta("twitter:image", imageUrl);
    setMeta("description", description);

    return () => {
      ["og:type", "og:url", "og:title", "og:description", "og:image",
       "twitter:card", "twitter:title", "twitter:description", "twitter:image",
       "description"].forEach((name) => {
        const el = document.querySelector(`meta[name="${name}"], meta[property="${name}"]`);
        if (el) el.remove();
      });
    };
  }, [report, token]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="flex flex-col items-center gap-4 text-muted-foreground">
          <Loader2 className="h-6 w-6 animate-spin" />
          <p>Loading report...</p>
        </div>
      </div>
    );
  }

  if (notFound) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle>Report not found</CardTitle>
            <CardDescription>
              The shared report link is invalid or has been removed.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex justify-center pt-0">
            <Button asChild variant="outline" size="sm" className="w-full">
              <Link to="/analyze">Start New Analysis</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle>Unable to load report</CardTitle>
          </CardHeader>
          <CardContent>
            <Alert variant="destructive">
              <AlertTitle>Error</AlertTitle>
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          </CardContent>
          <CardContent className="flex justify-center pt-0">
            <Button asChild variant="outline" size="sm" className="w-full">
              <Link to="/analyze">Start New Analysis</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!report) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle>Report not found</CardTitle>
            <CardDescription>
              The shared report link is invalid or has been removed.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex justify-center pt-0">
            <Button asChild variant="outline" size="sm" className="w-full">
              <Link to="/analyze">Start New Analysis</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  const savingsPercentage = report.savings_percentage ?? 0;

  return (
    <div className="min-h-screen bg-background">
      <div className="mx-auto max-w-2xl px-6 py-12">
        <Card>
          <CardHeader className="text-center">
            <CardTitle className="text-2xl">{report.title}</CardTitle>
            <CardDescription>
              Shared optimization report
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-3 gap-6 text-center">
              <div className="p-4 rounded-lg border bg-muted/50">
                <div className="text-xs text-muted-foreground uppercase tracking-wider">Current Monthly Cost</div>
                <div className="text-2xl font-semibold">{formatCurrency(report.current_monthly_cost)}</div>
              </div>
              <div className="p-4 rounded-lg border bg-muted/50">
                <div className="text-xs text-muted-foreground uppercase tracking-wider">Optimized Monthly Cost</div>
                <div className="text-2xl font-semibold">{formatCurrency(report.optimized_monthly_cost)}</div>
              </div>
              <div className="p-4 rounded-lg border bg-green-50 border-green-100">
                <div className="text-xs text-green-700 uppercase tracking-wider">Monthly Savings</div>
                <div className="text-2xl font-semibold text-green-700">
                  {formatCurrency(report.monthly_savings)}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-6 text-center">
              <div className="p-4 rounded-lg border bg-muted/50">
                <div className="text-xs text-muted-foreground uppercase tracking-wider">Annual Savings</div>
                <div className="text-xl font-semibold">{formatCurrency(report.annual_savings)}</div>
              </div>
              <div className="p-4 rounded-lg border bg-green-50 border-green-100">
                <div className="text-xs text-green-700 uppercase tracking-wider">Savings Percentage</div>
                <div className="text-xl font-semibold text-green-700">{savingsPercentage}%</div>
              </div>
            </div>

            <div className="p-4 rounded-lg border bg-muted/50 text-sm text-muted-foreground">
              <div className="text-xs text-muted-foreground uppercase tracking-wider mb-1">Generated</div>
              {new Date(report.created_at).toLocaleDateString(undefined, {
                year: "numeric",
                month: "long",
                day: "numeric",
              })}
            </div>
          </CardContent>
          <CardContent className="flex justify-center pt-0">
            <Button asChild variant="outline" size="sm" className="w-full">
              <Link to="/analyze">Start New Analysis</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default PublicReportPage;
