// AI Intake Component - Natural language workload description
"use client";

import { useState } from "react";
import { Sparkles, Loader2, AlertTriangle, Info } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import {
  Textarea,
} from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { parseIntake } from "@/services/api";
import type { IntakeParseResponse } from "@/types/workload";

interface AIWorkloadIntakeProps {
  onExtractionComplete: (extraction: IntakeParseResponse) => void;
  onSwitchToManual: () => void;
  providerOptions: { value: string; label: string }[];
  isProcessing: boolean;
}

const EXAMPLE_DESCRIPTIONS = [
  {
    label: "Customer Support (GPT-4o)",
    description: "I use GPT-4o for customer support. We receive around 50,000 requests every month. Each request uses approximately 1,000 input tokens and 500 output tokens. We have some repeated system prompts, and around 30% of requests can wait until the next day.",
  },
  {
    label: "Code Generation (Claude Sonnet)",
    description: "We use Claude Sonnet for code generation, approximately 20,000 requests monthly, with 2,000 input tokens and 1,000 output tokens per request. Quality is important, so we need a strong model.",
  },
  {
    label: "Document Summarization (Gemini Flash)",
    description: "We use Gemini Flash for document summarization. Around 100,000 requests monthly, 1,500 input tokens and 300 output tokens.",
  },
  {
    label: "Multiple Workloads",
    description: "We use GPT-4o for chat with 10,000 requests/month (1000 input, 500 output tokens). We also use Claude 3.5 Sonnet for code generation with 5,000 requests/month (2000 input, 1000 output tokens). The code generation needs high quality.",
  },
];

export function AIWorkloadIntake({
  onExtractionComplete,
  onSwitchToManual,
  providerOptions,
  isProcessing,
}: AIWorkloadIntakeProps) {
  const [description, setDescription] = useState("");
  const [providerPreference, setProviderPreference] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [selectedExample, setSelectedExample] = useState<string | null>(null);

  const handleExampleClick = (example: typeof EXAMPLE_DESCRIPTIONS[0]) => {
    setDescription(example.description);
    setSelectedExample(example.label);
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!description.trim()) {
      setError("Please enter a description of your workload");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const result = await parseIntake({
        description: description.trim(),
        provider_preference: providerPreference || undefined,
      });
      onExtractionComplete(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to extract workload. Please try again.";
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleClear = () => {
    setDescription("");
    setSelectedExample(null);
    setError(null);
  };

  return (
    <form id="ai-intake-form" onSubmit={handleSubmit}>
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-primary" />
                Describe Your AI Workload
              </CardTitle>
              <CardDescription>
                Enter a natural language description of your LLM usage. Our AI will extract structured workload data for optimization.
              </CardDescription>
            </div>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={onSwitchToManual}
              disabled={isProcessing || isSubmitting}
            >
              Manual Entry
            </Button>
          </div>
        </CardHeader>

      <CardContent className="space-y-6">
        {/* Provider Preference */}
        <div className="space-y-2">
          <Label htmlFor="provider-preference">Provider Preference (Optional)</Label>
          <Select
            value={providerPreference}
            onValueChange={setProviderPreference}
          >
            <SelectTrigger id="provider-preference">
              <SelectValue placeholder="Auto-detect from description" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="">Auto-detect</SelectItem>
              {providerOptions.map((p) => (
                <SelectItem key={p.value} value={p.value}>
                  {p.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <p className="text-xs text-muted-foreground">
            Helps disambiguate when you mention a model name used by multiple providers (e.g., "Llama")
          </p>
        </div>

        {/* Description Textarea */}
        <div className="space-y-2">
          <Label htmlFor="workload-description">Workload Description</Label>
          <Textarea
            id="workload-description"
            value={description}
            onChange={(e) => {
              setDescription(e.target.value);
              setSelectedExample(null);
            }}
            placeholder="Describe your LLM usage in plain English..."
            className="min-h-[140px] resize-y"
            rows={6}
            disabled={isSubmitting}
          />
          <div className="flex items-center justify-between">
            <span className="text-xs text-muted-foreground">
              {description.length} / 5000 characters
            </span>
            {description && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={handleClear}
                disabled={isSubmitting}
              >
                Clear
              </Button>
            )}
          </div>
        </div>

        {/* Example Descriptions */}
        <div className="space-y-2">
          <Label>Example Descriptions</Label>
          <div className="flex flex-wrap gap-2">
            {EXAMPLE_DESCRIPTIONS.map((example) => (
              <Button
                key={example.label}
                type="button"
                variant={selectedExample === example.label ? "default" : "outline"}
                size="sm"
                onClick={() => handleExampleClick(example)}
                disabled={isSubmitting}
                className="whitespace-nowrap"
              >
                {example.label}
              </Button>
            ))}
          </div>
          <p className="text-xs text-muted-foreground">
            Click an example to populate the description field
          </p>
        </div>

        {/* Error Alert */}
        {error && (
          <Alert variant="destructive">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Submit Button */}
        <Button
          type="submit"
          form="ai-intake-form"
          className="w-full"
          size="lg"
          disabled={isSubmitting || !description.trim()}
        >
          {isSubmitting ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Analyzing...
            </>
          ) : (
            <>
              <Sparkles className="mr-2 h-4 w-4" />
              Analyze My Workload
            </>
          )}
        </Button>

        {/* Info */}
        <div className="flex items-start gap-2 text-sm text-muted-foreground border-t pt-4">
          <Info className="h-4 w-4 mt-0.5 shrink-0" />
          <div>
            <p className="font-medium">What happens next:</p>
            <ol className="list-decimal list-inside mt-1 space-y-1">
              <li>AI extracts structured workload data from your description</li>
              <li>You review and edit the extracted fields</li>
              <li>Confirmed workloads are sent to the deterministic cost optimizer</li>
            </ol>
            <p className="mt-2">
              <strong>Note:</strong> AI does not calculate costs or savings. All financial calculations
              use our verified deterministic cost engine with official provider pricing.
            </p>
          </div>
        </div>
      </CardContent>
    </Card>
  </form>
);
}