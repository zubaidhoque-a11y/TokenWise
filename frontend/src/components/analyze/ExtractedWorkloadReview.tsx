// Extracted Workload Review Component
"use client";

import { useMemo } from "react";
import { useForm, useFieldArray, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { AlertTriangle, CheckCircle2, Loader2, Sparkles, Minimize2, Info, Trash2, Copy } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  CardFooter,
} from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Input,
} from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { cn } from "@/lib/utils";
import type { IntakeWorkloadItem, ModelInfo, WorkloadItem, ProviderId, TaskType, QualityRequirement } from "@/types/workload";
import { providerIdSchema, taskTypeSchema, qualityRequirementSchema } from "@/schemas/workload";

interface ExtractedWorkloadReviewProps {
  extraction: {
    workloads: IntakeWorkloadItem[];
    missing_information: string[];
    assumptions: string[];
    requires_user_review: boolean;
  };
  models: ModelInfo[];
  onConfirm: (workloads: WorkloadItem[]) => void;
  onBack: () => void;
  isSubmitting: boolean;
}

const providerLabels: Record<string, string> = {
  openai: "OpenAI",
  anthropic: "Anthropic",
  google: "Google Gemini",
  mistral: "Mistral AI",
  deepseek: "DeepSeek",
  groq: "Groq (Llama)",
};

const taskTypeLabels: Record<string, string> = {
  chat: "Chat",
  classification: "Classification / Extraction",
  summarization: "Summarisation",
  code_generation: "Code Generation",
  rag_qa: "RAG / Q&A",
  agentic: "Agentic / Multi-step",
};

const qualityLabels: Record<string, string> = {
  must_stay_frontier: "Must stay frontier",
  good_enough: "Good enough is fine",
  cheapest_that_works: "Cheapest that works",
};

const tierLabels: Record<string, string> = {
  frontier: "Frontier",
  mid: "Mid-tier",
  economical: "Economical",
};

const tierColors: Record<string, string> = {
  frontier: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200",
  mid: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  economical: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
};

function formatModelPrice(value: number | null | undefined): string {
  return value === null || value === undefined || !Number.isFinite(value) ? "—" : `$${value}/M`;
}

const intakeWorkloadSchema = z.object({
  provider: providerIdSchema,
  model: z.string().min(1, "Model is required"),
  monthly_requests: z.number().int().min(0, "Monthly requests must be non-negative"),
  avg_input_tokens: z.number().int().min(0, "Input tokens must be non-negative"),
  avg_output_tokens: z.number().int().min(0, "Output tokens must be non-negative"),
  task_type: taskTypeSchema,
  quality_requirement: qualityRequirementSchema,
  repeated_prefix_percentage: z.number().int().min(0, "Must be at least 0").max(100, "Must be at most 100"),
  batch_eligible_percentage: z.number().int().min(0, "Must be at least 0").max(100, "Must be at most 100"),
  inferred_fields: z.array(z.string()),
  needs_confirmation: z.array(z.string()),
});

const workloadArraySchema = z.array(intakeWorkloadSchema);

type ReviewWorkloadForm = z.infer<typeof intakeWorkloadSchema>;

export function ExtractedWorkloadReview({
  extraction,
  models,
  onConfirm,
  onBack,
  isSubmitting,
}: ExtractedWorkloadReviewProps) {
  const providerModels = useMemo(() => {
    const byProvider: Record<string, ModelInfo[]> = {};
    for (const model of models) {
      if (!byProvider[model.provider_id]) {
        byProvider[model.provider_id] = [];
      }
      byProvider[model.provider_id].push(model);
    }
    return byProvider;
  }, [models]);

  // Convert extraction workloads to form values
  const defaultValues = useMemo(() => ({
    workloads: extraction.workloads.map((wl) => ({
      provider: wl.provider as ProviderId,
      model: wl.model,
      monthly_requests: wl.monthly_requests ?? 0,
      avg_input_tokens: wl.avg_input_tokens ?? 0,
      avg_output_tokens: wl.avg_output_tokens ?? 0,
      task_type: wl.task_type as TaskType,
      quality_requirement: wl.quality_requirement as QualityRequirement,
      repeated_prefix_percentage: wl.repeated_prefix_percentage,
      batch_eligible_percentage: wl.batch_eligible_percentage,
      inferred_fields: wl.inferred_fields,
      needs_confirmation: wl.needs_confirmation,
    })),
  }), [extraction.workloads]);

  const form = useForm<{ workloads: ReviewWorkloadForm[] }>({
    resolver: zodResolver(z.object({ workloads: workloadArraySchema })),
    defaultValues,
    mode: "onChange",
  });

  const { fields, append, remove, update } = useFieldArray({
    control: form.control,
    name: "workloads",
  });

  const handleProviderChange = (index: number, provider: string) => {
    const current = form.getValues(`workloads.${index}`);
    update(index, { ...current, provider: provider as ProviderId, model: "" });
  };

  const handleConfirm = () => {
    const data = form.getValues("workloads");

    // Convert to WorkloadItem format (only include complete workloads)
    const workloads: WorkloadItem[] = data
      .filter((wl) =>
        wl.monthly_requests > 0 &&
        wl.avg_input_tokens > 0 &&
        wl.avg_output_tokens > 0
      )
      .map((wl) => ({
        provider_id: wl.provider as WorkloadItem["provider_id"],
        model_id: wl.model,
        monthly_requests: wl.monthly_requests,
        average_input_tokens: wl.avg_input_tokens,
        average_output_tokens: wl.avg_output_tokens,
        task_type: wl.task_type as WorkloadItem["task_type"],
        quality_requirement: wl.quality_requirement as WorkloadItem["quality_requirement"],
        repeated_prefix_share: wl.repeated_prefix_percentage,
        batch_eligible_share: wl.batch_eligible_percentage,
      }));

    if (workloads.length === 0) {
      // This shouldn't happen due to validation, but just in case
      return;
    }

    onConfirm(workloads);
  };

  const handleBack = () => {
    onBack();
  };

  // Check if each workload is complete (has all required fields)
  const workloadCompleteness = useMemo(() => {
    return fields.map((_, index) => {
      const value = form.getValues(`workloads.${index}`);
      const requiredFields = ["provider", "model", "monthly_requests", "avg_input_tokens", "avg_output_tokens"];
      const missing = requiredFields.filter((f) => {
        const val = value[f as keyof typeof value];
        return val === null || val === undefined || val === "" || (typeof val === "number" && val <= 0);
      });
      return { index, missing, isComplete: missing.length === 0 };
    });
  }, [fields, form]);

  const completeCount = workloadCompleteness.filter((w) => w.isComplete).length;
  const incompleteCount = workloadCompleteness.filter((w) => !w.isComplete).length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-primary" />
            Review Extracted Workloads
          </h2>
          <p className="text-sm text-muted-foreground mt-1">
            {extraction.workloads.length} workload(s) extracted from your description.
            {completeCount > 0 && <span className="text-green-600 dark:text-green-400 ml-2">✓ {completeCount} complete</span>}
            {incompleteCount > 0 && <span className="text-amber-600 dark:text-amber-400 ml-2">⚠ {incompleteCount} incomplete</span>}
          </p>
        </div>
        <Button variant="outline" onClick={handleBack} disabled={isSubmitting}>
          Back to Description
        </Button>
      </div>

      {/* Missing Information Alert */}
      {(extraction.missing_information.length > 0 || extraction.assumptions.length > 0) && (
        <Alert>
          <AlertTriangle className="h-4 w-4" />
          <AlertDescription>
            <div className="space-y-2">
              {extraction.missing_information.length > 0 && (
                <div>
                  <p className="font-medium">Missing Information:</p>
                  <ul className="list-disc list-inside text-sm mt-1 space-y-1">
                    {extraction.missing_information.map((item, i) => (
                      <li key={i} className="text-amber-600 dark:text-amber-400">{item}</li>
                    ))}
                  </ul>
                </div>
              )}
              {extraction.assumptions.length > 0 && (
                <div>
                  <p className="font-medium">Assumptions Made:</p>
                  <ul className="list-disc list-inside text-sm mt-1 space-y-1">
                    {extraction.assumptions.map((item, i) => (
                      <li key={i} className="text-blue-600 dark:text-blue-400">{item}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </AlertDescription>
        </Alert>
      )}

      {/* Workload Cards */}
      <div className="space-y-4">
        {fields.map((field, index) => {
          const completeness = workloadCompleteness[index];
          const currentProvider = form.getValues(`workloads.${index}.provider`);
          const availableModels = currentProvider ? providerModels[currentProvider] ?? [] : [];
          const inferredFields = form.getValues(`workloads.${index}.inferred_fields`) || [];
          const needsConfirmation = form.getValues(`workloads.${index}.needs_confirmation`) || [];

          return (
            <Card key={field.id} className={cn("overflow-hidden", !completeness.isComplete && "border-amber-300 dark:border-amber-700")}>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg flex items-center gap-2">
                    Workload #{index + 1}
                    {!completeness.isComplete && (
                      <Badge variant="secondary" className="gap-1">
                        <AlertTriangle className="h-3 w-3" />
                        Incomplete
                      </Badge>
                    )}
                    {completeness.isComplete && (
                      <Badge variant="default" className="gap-1">
                        <CheckCircle2 className="h-3 w-3" />
                        Complete
                      </Badge>
                    )}
                  </CardTitle>
                  <div className="flex items-center gap-2">
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        const current = form.getValues(`workloads.${index}`);
                        const workloads = form.getValues("workloads");
                        const newWorkloads = [...workloads];
                        newWorkloads.splice(index + 1, 0, { ...current });
                        form.setValue("workloads", newWorkloads);
                      }}
                      disabled={isSubmitting}
                    >
                      <Copy className="h-4 w-4" />
                    </Button>
                    {fields.length > 1 && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => remove(index)}
                        disabled={isSubmitting}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    )}
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                  {/* Provider */}
                  <div className="space-y-1.5">
                    <Label htmlFor={`provider-${index}`}>Provider</Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.provider`}
                      render={({ field }) => (
                        <Select
                          onValueChange={(value) => {
                            field.onChange(value);
                            handleProviderChange(index, value);
                          }}
                          value={field.value}
                        >
                          <SelectTrigger id={`provider-${index}`}>
                            <SelectValue placeholder="Select provider" />
                          </SelectTrigger>
                          <SelectContent>
                            {providerIdSchema.options.map((p) => (
                              <SelectItem key={p} value={p}>
                                {providerLabels[p]}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      )}
                    />
                    {form.formState.errors.workloads?.[index]?.provider && (
                      <p className="text-sm text-destructive">
                        {form.formState.errors.workloads[index].provider.message}
                      </p>
                    )}
                  </div>

                  {/* Model */}
                  <div className="space-y-1.5">
                    <Label htmlFor={`model-${index}`}>Model</Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.model`}
                      render={({ field }) => {
                        const selectedModel = availableModels.find((m) => m.model_id === field.value);
                        return (
                          <>
                            <Select
                              onValueChange={field.onChange}
                              value={field.value}
                              disabled={!currentProvider || availableModels.length === 0}
                            >
                              <SelectTrigger id={`model-${index}`}>
                                <SelectValue placeholder="Select model" className="min-w-0" />
                              </SelectTrigger>
                              <SelectContent>
                                {availableModels.map((m) => (
                                  <SelectItem key={m.model_id} value={m.model_id}>
                                    <span className="font-medium">{m.display_name}</span>
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                            {selectedModel && (
                              <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
                                <span className={cn("shrink-0 rounded px-1.5 py-0.5", tierColors[selectedModel.tier])}>
                                  {tierLabels[selectedModel.tier]}
                                </span>
                                <span className="truncate">
                                  Input: {formatModelPrice(selectedModel.input_price_per_million)}
                                </span>
                                <span className="truncate">
                                  Output: {formatModelPrice(selectedModel.output_price_per_million)}
                                </span>
                                {selectedModel.cache_read_price_per_million && (
                                  <span className="truncate">
                                    Cache read: {formatModelPrice(selectedModel.cache_read_price_per_million)}
                                  </span>
                                )}
                                {selectedModel.batch_supported && (
                                  <span className="truncate">
                                    Batch: {selectedModel.batch_discount ? `${selectedModel.batch_discount * 100}%` : "N/A"} off
                                  </span>
                                )}
                              </div>
                            )}
                          </>
                        );
                      }}
                    />
                    {form.formState.errors.workloads?.[index]?.model && (
                      <p className="text-sm text-destructive">
                        {form.formState.errors.workloads[index].model.message}
                      </p>
                    )}
                  </div>

                  {/* Monthly Requests */}
                  <div className="space-y-1.5 relative">
                    <Label htmlFor={`requests-${index}`}>Monthly Requests</Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.monthly_requests`}
                      render={({ field }) => (
                        <Input
                          id={`requests-${index}`}
                          type="number"
                          min="0"
                          step="1000"
                          value={field.value}
                          onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                          placeholder="10,000"
                        />
                      )}
                    />
                    {inferredFields.includes("monthly_requests") && (
                      <Badge variant="outline" className="absolute top-6 right-0 text-xs h-5 gap-1">
                        <Sparkles className="h-3 w-3" />
                        Inferred
                      </Badge>
                    )}
                    {needsConfirmation.includes("monthly_requests") && (
                      <Badge variant="secondary" className="absolute top-6 right-0 text-xs h-5 gap-1">
                        <AlertTriangle className="h-3 w-3" />
                        Confirm
                      </Badge>
                    )}
                    {form.formState.errors.workloads?.[index]?.monthly_requests && (
                      <p className="text-sm text-destructive mt-1">
                        {form.formState.errors.workloads[index].monthly_requests.message}
                      </p>
                    )}
                  </div>

                  {/* Avg Input Tokens */}
                  <div className="space-y-1.5 relative">
                    <Label htmlFor={`input-tokens-${index}`}>Avg Input Tokens</Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.avg_input_tokens`}
                      render={({ field }) => (
                        <Input
                          id={`input-tokens-${index}`}
                          type="number"
                          min="0"
                          step="100"
                          value={field.value}
                          onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                          placeholder="1,000"
                        />
                      )}
                    />
                    {inferredFields.includes("avg_input_tokens") && (
                      <Badge variant="outline" className="absolute top-6 right-0 text-xs h-5 gap-1">
                        <Sparkles className="h-3 w-3" />
                        Inferred
                      </Badge>
                    )}
                    {needsConfirmation.includes("avg_input_tokens") && (
                      <Badge variant="secondary" className="absolute top-6 right-0 text-xs h-5 gap-1">
                        <AlertTriangle className="h-3 w-3" />
                        Confirm
                      </Badge>
                    )}
                    {form.formState.errors.workloads?.[index]?.avg_input_tokens && (
                      <p className="text-sm text-destructive mt-1">
                        {form.formState.errors.workloads[index].avg_input_tokens.message}
                      </p>
                    )}
                  </div>

                  {/* Avg Output Tokens */}
                  <div className="space-y-1.5 relative">
                    <Label htmlFor={`output-tokens-${index}`}>Avg Output Tokens</Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.avg_output_tokens`}
                      render={({ field }) => (
                        <Input
                          id={`output-tokens-${index}`}
                          type="number"
                          min="0"
                          step="100"
                          value={field.value}
                          onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                          placeholder="500"
                        />
                      )}
                    />
                    {inferredFields.includes("avg_output_tokens") && (
                      <Badge variant="outline" className="absolute top-6 right-0 text-xs h-5 gap-1">
                        <Sparkles className="h-3 w-3" />
                        Inferred
                      </Badge>
                    )}
                    {needsConfirmation.includes("avg_output_tokens") && (
                      <Badge variant="secondary" className="absolute top-6 right-0 text-xs h-5 gap-1">
                        <AlertTriangle className="h-3 w-3" />
                        Confirm
                      </Badge>
                    )}
                    {form.formState.errors.workloads?.[index]?.avg_output_tokens && (
                      <p className="text-sm text-destructive mt-1">
                        {form.formState.errors.workloads[index].avg_output_tokens.message}
                      </p>
                    )}
                  </div>

                  {/* Task Type */}
                  <div className="space-y-1.5 relative">
                    <Label htmlFor={`task-${index}`}>Task Type</Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.task_type`}
                      render={({ field }) => (
                        <Select onValueChange={field.onChange} value={field.value}>
                          <SelectTrigger id={`task-${index}`}>
                            <SelectValue placeholder="Select task type" />
                          </SelectTrigger>
                          <SelectContent>
                            {taskTypeSchema.options.map((t) => (
                              <SelectItem key={t} value={t}>
                                {taskTypeLabels[t]}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      )}
                    />
                    {inferredFields.includes("task_type") && (
                      <Badge variant="outline" className="mt-1 text-xs">
                        <Sparkles className="h-3 w-3" />
                        Inferred
                      </Badge>
                    )}
                    {needsConfirmation.includes("task_type") && (
                      <Badge variant="secondary" className="mt-1 text-xs">
                        <AlertTriangle className="h-3 w-3" />
                        Confirm
                      </Badge>
                    )}
                    {form.formState.errors.workloads?.[index]?.task_type && (
                      <p className="text-sm text-destructive">
                        {form.formState.errors.workloads[index].task_type.message}
                      </p>
                    )}
                  </div>

                  {/* Quality Requirement */}
                  <div className="space-y-1.5 relative">
                    <Label htmlFor={`quality-${index}`}>Quality Requirement</Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.quality_requirement`}
                      render={({ field }) => (
                        <Select onValueChange={field.onChange} value={field.value}>
                          <SelectTrigger id={`quality-${index}`}>
                            <SelectValue placeholder="Select quality" />
                          </SelectTrigger>
                          <SelectContent>
                            {qualityRequirementSchema.options.map((q) => (
                              <SelectItem key={q} value={q}>
                                {qualityLabels[q]}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      )}
                    />
                    {inferredFields.includes("quality_requirement") && (
                      <Badge variant="outline" className="mt-1 text-xs">
                        <Sparkles className="h-3 w-3" />
                        Inferred
                      </Badge>
                    )}
                    {needsConfirmation.includes("quality_requirement") && (
                      <Badge variant="secondary" className="mt-1 text-xs">
                        <AlertTriangle className="h-3 w-3" />
                        Confirm
                      </Badge>
                    )}
                    {form.formState.errors.workloads?.[index]?.quality_requirement && (
                      <p className="text-sm text-destructive">
                        {form.formState.errors.workloads[index].quality_requirement.message}
                      </p>
                    )}
                  </div>

                  {/* Repeated Prefix Share */}
                  <div className="space-y-1.5">
                    <Label htmlFor={`prefix-${index}`}>
                      Repeated-Prefix Share (%)
                      <Info className="ml-1 h-3 w-3 text-muted-foreground" />
                    </Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.repeated_prefix_percentage`}
                      render={({ field }) => (
                        <Input
                          id={`prefix-${index}`}
                          type="number"
                          min="0"
                          max="100"
                          step="5"
                          value={field.value}
                          onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                          placeholder="50"
                        />
                      )}
                    />
                    <p className="text-xs text-muted-foreground">
                      % of input tokens that are repeated prefixes (for caching)
                    </p>
                    {form.formState.errors.workloads?.[index]?.repeated_prefix_percentage && (
                      <p className="text-sm text-destructive">
                        {form.formState.errors.workloads[index].repeated_prefix_percentage.message}
                      </p>
                    )}
                  </div>

                  {/* Batch Eligible Share */}
                  <div className="space-y-1.5">
                    <Label htmlFor={`batch-${index}`}>
                      Batch-Eligible Share (%)
                      <Info className="ml-1 h-3 w-3 text-muted-foreground" />
                    </Label>
                    <Controller
                      control={form.control}
                      name={`workloads.${index}.batch_eligible_percentage`}
                      render={({ field }) => (
                        <Input
                          id={`batch-${index}`}
                          type="number"
                          min="0"
                          max="100"
                          step="5"
                          value={field.value}
                          onChange={(e) => field.onChange(parseInt(e.target.value) || 0)}
                          placeholder="30"
                        />
                      )}
                    />
                    <p className="text-xs text-muted-foreground">
                      % of requests that can wait up to 24 hours (for batch processing)
                    </p>
                    {form.formState.errors.workloads?.[index]?.batch_eligible_percentage && (
                      <p className="text-sm text-destructive">
                        {form.formState.errors.workloads[index].batch_eligible_percentage.message}
                      </p>
                    )}
                  </div>
                </div>

                {/* Missing fields indicator */}
                {!completeness.isComplete && (
                  <div className="pt-4 border-t bg-amber-50 dark:bg-amber-900/20 rounded-lg p-4">
                    <div className="flex items-center gap-2 text-amber-800 dark:text-amber-200">
                      <AlertTriangle className="h-4 w-4" />
                      <span className="font-medium">
                        Missing required fields: {completeness.missing.join(", ")}
                      </span>
                    </div>
                    <p className="text-sm text-amber-700 dark:text-amber-300 mt-1">
                      Complete these fields to enable optimization for this workload.
                    </p>
                  </div>
                )}

                {/* Estimated baseline cost preview */}
                {completeness.isComplete && (
                  <div className="pt-4 border-t bg-muted/50 rounded-lg p-4">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-muted-foreground">
                        Estimated baseline monthly cost:
                      </span>
                      <span className="font-mono text-lg font-semibold">
                        {calculateBaselineCost(form.getValues(`workloads.${index}`), models)}
                      </span>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          );
        })}

        {fields.length === 0 && (
          <div className="text-center py-12">
            <p className="text-muted-foreground">No workloads extracted.</p>
            <Button
              type="button"
              variant="outline"
              className="mt-2"
              onClick={() => append({ ...defaultWorkloadItem })}
              disabled={isSubmitting}
            >
              Add Workload Manually
            </Button>
          </div>
        )}
      </div>

      {/* Add Workload Button */}
      <Button
        type="button"
        variant="outline"
        size="sm"
        onClick={() => append({ ...defaultWorkloadItem })}
        disabled={isSubmitting}
        className="w-full"
      >
        <Copy className="mr-2 h-4 w-4" />
        Add Another Workload Manually
      </Button>

      {/* Legend */}
      <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground border-t pt-4">
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="gap-1">
            <Sparkles className="h-3 w-3" />
            Inferred
          </Badge>
          <span>AI inferred this value from context</span>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="secondary" className="gap-1">
            <AlertTriangle className="h-3 w-3" />
            Confirm
          </Badge>
          <span>Ambiguous value requiring your confirmation</span>
        </div>
      </div>

      {/* Confirm Button */}
      <CardFooter className="flex justify-end gap-4">
        <Button variant="outline" onClick={handleBack} disabled={isSubmitting}>
          <Minimize2 className="mr-2 h-4 w-4" />
          Back
        </Button>
        <Button
          type="button"
          onClick={handleConfirm}
          disabled={isSubmitting || completeCount === 0}
          size="lg"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Calculating Savings...
            </>
          ) : (
            <>
              <Sparkles className="mr-2 h-4 w-4" />
              Calculate Savings
            </>
          )}
        </Button>
      </CardFooter>
    </div>
  );
}

const defaultWorkloadItem: ReviewWorkloadForm = {
  provider: "openai",
  model: "",
  monthly_requests: 10000,
  avg_input_tokens: 1000,
  avg_output_tokens: 500,
  task_type: "chat",
  quality_requirement: "good_enough",
  repeated_prefix_percentage: 50,
  batch_eligible_percentage: 30,
  inferred_fields: [],
  needs_confirmation: [],
};

function calculateBaselineCost(field: ReviewWorkloadForm, models: ModelInfo[]): string {
  const provider = field.provider;
  const modelId = field.model;
  const requests = field.monthly_requests || 0;
  const inputTokens = field.avg_input_tokens || 0;
  const outputTokens = field.avg_output_tokens || 0;

  if (!provider || !modelId) return "—";

  const model = models.find((m) => m.provider_id === provider && m.model_id === modelId);
  if (!model) return "—";

  const inputPrice: number | null | undefined = model.input_price_per_million;
  const outputPrice: number | null | undefined = model.output_price_per_million;
  if (inputPrice === null || inputPrice === undefined || outputPrice === null || outputPrice === undefined) {
    return "—";
  }
  if (!Number.isFinite(inputPrice) || !Number.isFinite(outputPrice)) return "—";

  const monthlyInput = requests * inputTokens;
  const monthlyOutput = requests * outputTokens;
  const cost = (monthlyInput / 1_000_000) * inputPrice +
               (monthlyOutput / 1_000_000) * outputPrice;

  if (!Number.isFinite(cost)) return "—";

  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(cost);
}