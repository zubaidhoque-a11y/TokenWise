// Zod validation schemas for workload form
import { z } from "zod";

export const providerIdSchema = z.enum([
  "openai",
  "anthropic",
  "google",
  "mistral",
  "deepseek",
  "groq",
]);

export const taskTypeSchema = z.enum([
  "chat",
  "classification",
  "summarization",
  "code_generation",
  "rag_qa",
  "agentic",
]);

export const qualityRequirementSchema = z.enum([
  "must_stay_frontier",
  "good_enough",
  "cheapest_that_works",
]);

export const workloadItemSchema = z.object({
  provider_id: providerIdSchema,
  model_id: z.string().min(1, "Model is required"),
  monthly_requests: z.number().int().min(0, "Monthly requests must be non-negative"),
  average_input_tokens: z.number().int().min(0, "Input tokens must be non-negative"),
  average_output_tokens: z.number().int().min(0, "Output tokens must be non-negative"),
  task_type: taskTypeSchema,
  quality_requirement: qualityRequirementSchema,
  repeated_prefix_share: z.number().int().min(0, "Must be at least 0").max(100, "Must be at most 100"),
  batch_eligible_share: z.number().int().min(0, "Must be at least 0").max(100, "Must be at most 100"),
});

export const optimizeRequestSchema = z.object({
  workloads: z.array(workloadItemSchema).min(1, "At least one workload is required"),
});

export type WorkloadItemForm = z.infer<typeof workloadItemSchema>;
export type OptimizeRequestForm = z.infer<typeof optimizeRequestSchema>;

// Default values
export const defaultWorkloadItem: WorkloadItemForm = {
  provider_id: "openai",
  model_id: "",
  monthly_requests: 10000,
  average_input_tokens: 1000,
  average_output_tokens: 500,
  task_type: "chat",
  quality_requirement: "good_enough",
  repeated_prefix_share: 50,
  batch_eligible_share: 30,
};
