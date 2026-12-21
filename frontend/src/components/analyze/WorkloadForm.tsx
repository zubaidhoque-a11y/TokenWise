// Workload Input Form Component
"use client";

import { useMemo } from "react";
import { useForm, useFieldArray, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { Plus, Trash2, Copy, Loader2, Info } from "lucide-react";
import {
  workloadItemSchema,
  type WorkloadItemForm,
  defaultWorkloadItem,
  providerIdSchema,
  taskTypeSchema,
  qualityRequirementSchema,
} from "@/schemas/workload";
import type { ModelInfo } from "@/types/workload";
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
import {
  Label,
} from "@/components/ui/label";
import { cn } from "@/lib/utils";

interface WorkloadFormProps {
  models: ModelInfo[];
  onSubmit: (data: WorkloadItemForm[]) => void;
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

const workloadArraySchema = z.array(workloadItemSchema).min(1);

export function WorkloadForm({ models, onSubmit, isSubmitting }: WorkloadFormProps) {
  // Pre-compute models by provider (derived state, no useEffect needed)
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

  const form = useForm<{ workloads: WorkloadItemForm[] }>({
    resolver: zodResolver(z.object({ workloads: workloadArraySchema })),
    defaultValues: {
      workloads: [{ ...defaultWorkloadItem, model_id: "" }],
    },
    mode: "onChange",
  });

  const { fields, append, remove, update } = useFieldArray({
    control: form.control,
    name: "workloads",
  });

  const handleProviderChange = (index: number, providerId: string) => {
    const current = form.getValues(`workloads.${index}`);
    update(index, { ...current, provider_id: providerId as any, model_id: "" });
  };

  const handleSubmit = (data: { workloads: WorkloadItemForm[] }) => {
    onSubmit(data.workloads);
  };

  return (
    <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold">Workload Lines</h2>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => append({ ...defaultWorkloadItem })}
          disabled={isSubmitting}
        >
          <Plus className="mr-2 h-4 w-4" /> Add Workload
        </Button>
      </div>

      {fields.map((field, index) => (
        <Card key={field.id} className="overflow-hidden">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg">Workload #{index + 1}</CardTitle>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    const current = form.getValues(`workloads.${index}`);
                    // Insert a duplicate after the current index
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
                  name={`workloads.${index}.provider_id`}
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
                {form.formState.errors.workloads?.[index]?.provider_id && (
                  <p className="text-sm text-destructive">
                    {form.formState.errors.workloads[index].provider_id.message}
                  </p>
                )}
              </div>

              {/* Model */}
              <div className="space-y-1.5">
                <Label htmlFor={`model-${index}`}>Model</Label>
                <Controller
                  control={form.control}
                  name={`workloads.${index}.model_id`}
                  render={({ field }) => {
                    const currentProvider = form.getValues(`workloads.${index}.provider_id`);
                    const availableModels = currentProvider ? providerModels[currentProvider] ?? [] : [];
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
                {form.formState.errors.workloads?.[index]?.model_id && (
                  <p className="text-sm text-destructive">
                    {form.formState.errors.workloads[index].model_id.message}
                  </p>
                )}
              </div>

              {/* Monthly Requests */}
              <div className="space-y-1.5">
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
                {form.formState.errors.workloads?.[index]?.monthly_requests && (
                  <p className="text-sm text-destructive">
                    {form.formState.errors.workloads[index].monthly_requests.message}
                  </p>
                )}
              </div>

              {/* Avg Input Tokens */}
              <div className="space-y-1.5">
                <Label htmlFor={`input-tokens-${index}`}>Avg Input Tokens</Label>
                <Controller
                  control={form.control}
                  name={`workloads.${index}.average_input_tokens`}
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
                {form.formState.errors.workloads?.[index]?.average_input_tokens && (
                  <p className="text-sm text-destructive">
                    {form.formState.errors.workloads[index].average_input_tokens.message}
                  </p>
                )}
              </div>

              {/* Avg Output Tokens */}
              <div className="space-y-1.5">
                <Label htmlFor={`output-tokens-${index}`}>Avg Output Tokens</Label>
                <Controller
                  control={form.control}
                  name={`workloads.${index}.average_output_tokens`}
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
                {form.formState.errors.workloads?.[index]?.average_output_tokens && (
                  <p className="text-sm text-destructive">
                    {form.formState.errors.workloads[index].average_output_tokens.message}
                  </p>
                )}
              </div>

              {/* Task Type */}
              <div className="space-y-1.5">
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
                {form.formState.errors.workloads?.[index]?.task_type && (
                  <p className="text-sm text-destructive">
                    {form.formState.errors.workloads[index].task_type.message}
                  </p>
                )}
              </div>

              {/* Quality Requirement */}
              <div className="space-y-1.5">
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
                  name={`workloads.${index}.repeated_prefix_share`}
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
                {form.formState.errors.workloads?.[index]?.repeated_prefix_share && (
                  <p className="text-sm text-destructive">
                    {form.formState.errors.workloads[index].repeated_prefix_share.message}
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
                  name={`workloads.${index}.batch_eligible_share`}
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
                {form.formState.errors.workloads?.[index]?.batch_eligible_share && (
                  <p className="text-sm text-destructive">
                    {form.formState.errors.workloads[index].batch_eligible_share.message}
                  </p>
                )}
              </div>
            </div>

            {/* Estimated baseline cost preview */}
            <div className="pt-4 border-t bg-muted/50 rounded-lg p-4">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-muted-foreground">
                  Estimated baseline monthly cost:
                </span>
                <span className="font-mono text-lg font-semibold">
                  {calculateBaselineCost(fields[index], models)}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}

      {fields.length === 0 && (
        <div className="text-center py-12">
          <p className="text-muted-foreground">No workloads added yet.</p>
          <Button
            type="button"
            variant="outline"
            className="mt-2"
            onClick={() => append({ ...defaultWorkloadItem })}
            disabled={isSubmitting}
          >
            Add First Workload
          </Button>
        </div>
      )}

      <CardFooter className="flex justify-end gap-4">
        <Button type="submit" disabled={isSubmitting || fields.length === 0} size="lg">
          {isSubmitting ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Calculating...
            </>
          ) : (
            "Calculate Savings"
          )}
        </Button>
      </CardFooter>
    </form>
  );
}

function calculateBaselineCost(field: any, models: ModelInfo[]): string {
  const provider = field.provider_id;
  const modelId = field.model_id;
  const requests = field.monthly_requests || 0;
  const inputTokens = field.average_input_tokens || 0;
  const outputTokens = field.average_output_tokens || 0;

  if (!provider || !modelId) return "—";

  const model = models.find((m) => m.provider_id === provider && m.model_id === modelId);
  if (!model) return "—";

  const monthlyInput = requests * inputTokens;
  const monthlyOutput = requests * outputTokens;
  const cost = (monthlyInput / 1_000_000) * model.input_price_per_million +
               (monthlyOutput / 1_000_000) * model.output_price_per_million;

  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(cost);
}
