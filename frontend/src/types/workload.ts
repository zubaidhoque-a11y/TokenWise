// Types for workload input
export type ProviderId =
  | "openai"
  | "anthropic"
  | "google"
  | "mistral"
  | "deepseek"
  | "groq";

export type TaskType =
  | "chat"
  | "classification"
  | "summarization"
  | "code_generation"
  | "rag_qa"
  | "agentic";

export type QualityRequirement =
  | "must_stay_frontier"
  | "good_enough"
  | "cheapest_that_works";

export interface ModelInfo {
  provider_id: string;
  provider_name: string;
  model_id: string;
  display_name: string;
  tier: string;
  supported_tasks: string[];
  input_price_per_million: number;
  output_price_per_million: number;
  cache_read_price_per_million: number | null;
  cache_write_price_per_million: number | null;
  batch_supported: boolean;
  batch_discount: number | null;
  source_url: string;
  verified_at: string;
}

export interface WorkloadItem {
  provider_id: ProviderId;
  model_id: string;
  monthly_requests: number;
  average_input_tokens: number;
  average_output_tokens: number;
  task_type: TaskType;
  quality_requirement: QualityRequirement;
  repeated_prefix_share: number;
  batch_eligible_share: number;
}

export interface ModelsResponse {
  models: ModelInfo[];
}

export interface OptimizeRequest {
  workloads: WorkloadItem[];
}

// AI Intake Types
export interface IntakeWorkloadItem {
  provider: string;
  model: string;
  monthly_requests: number | null;
  avg_input_tokens: number | null;
  avg_output_tokens: number | null;
  task_type: string;
  quality_requirement: string;
  repeated_prefix_percentage: number;
  batch_eligible_percentage: number;
  inferred_fields: string[];
  needs_confirmation: string[];
}

export interface IntakeParseRequest {
  description: string;
  provider_preference?: string;
}

export interface IntakeParseResponse {
  workloads: IntakeWorkloadItem[];
  missing_information: string[];
  assumptions: string[];
  requires_user_review: boolean;
}

export interface CostBreakdown {
  input_token_cost: number;
  output_token_cost: number;
  total_monthly_cost: number;
  total_annual_cost: number;
}

export interface OptimizationLever {
  name: string;
  description: string;
  monthly_savings: number;
  percentage_savings: number;
  assumptions: string[];
}

export interface WorkloadOptimizationResult {
  workload_index: number;
  current_model: string;
  recommended_model: string;
  current_cost: CostBreakdown;
  recommended_cost: CostBreakdown;
  monthly_savings: number;
  annual_savings: number;
  recommendation_reason: string;
  alternative_models: AlternativeModel[];
  lever_breakdown: OptimizationLever[];
}

export interface AlternativeModel {
  provider_id: string;
  model_id: string;
  display_name: string;
  tier: string;
  monthly_cost: number;
  annual_cost: number;
  input_price_per_million: number;
  output_price_per_million: number;
  tradeoffs: string[];
}

export interface OptimizeResponse {
  current_monthly_total: number;
  recommended_monthly_total: number;
  monthly_savings: number;
  annual_savings: number;
  workload_results: WorkloadOptimizationResult[];
  assumptions: string[];
  pricing_sources: string[];
}

export interface ApiError {
  detail: unknown;
}

// Form persistence types
export interface StoredWorkloadData {
  version: number;
  workloads: WorkloadItem[];
  updated_at: string;
}

// Report and Lead Types
export interface Report {
  id: string;
  title: string;
  workload_input: Record<string, unknown>;
  optimization_results: Record<string, unknown>;
  current_monthly_cost: number;
  optimized_monthly_cost: number;
  monthly_savings: number;
  annual_savings: number;
  savings_percentage: number | null;
  created_at: string;
}

export interface ReportCreate {
  title: string;
  workload_input: Record<string, unknown>;
  optimization_results: Record<string, unknown>;
  current_monthly_cost: number;
  optimized_monthly_cost: number;
  monthly_savings: number;
  annual_savings: number;
  savings_percentage?: number;
}

export interface Lead {
  id: string;
  email: string;
  report_id: string;
  email_sent: boolean;
  email_sent_at: string | null;
  created_at: string;
}

export interface LeadCreate {
  email: string;
  report_id: string;
}

export interface PriceDropAlert {
  id: string;
  email: string;
  report_id: string | null;
  monthly_savings: number;
  created_at: string;
}

export interface PriceDropAlertCreate {
  email: string;
  report_id?: string | null;
  monthly_savings: number;
}

// Public report sharing types
export interface PublicReportResponse {
  title: string;
  current_monthly_cost: number;
  optimized_monthly_cost: number;
  monthly_savings: number;
  annual_savings: number;
  savings_percentage: number | null;
  optimization_results: Record<string, unknown>;
  created_at: string;
}
