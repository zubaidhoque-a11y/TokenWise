// API service layer
import type {
  ModelsResponse,
  ModelInfo,
  OptimizeRequest,
  OptimizeResponse,
  ApiError,
  IntakeParseRequest,
  IntakeParseResponse,
  Report,
  ReportCreate,
  Lead,
  LeadCreate,
  PriceDropAlert,
  PriceDropAlertCreate,
  PublicReportResponse,
} from "@/types/workload";

const API_BASE = "/api/v1";

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error: ApiError = await response.json().catch(() => ({
      detail: "An unknown error occurred",
    }));
    const detail = error.detail;
    let message: string;
    if (typeof detail === "string") {
      message = detail;
    } else if (Array.isArray(detail)) {
      message = detail
        .map((d: unknown) => (typeof d === "object" && d !== null && "msg" in d ? String(d.msg) : String(d)))
        .join("; ");
    } else if (typeof detail === "object" && detail !== null && "message" in detail) {
      message = String((detail as { message: unknown }).message);
    } else {
      message = `HTTP error ${response.status}`;
    }
    throw new Error(message || `HTTP error ${response.status}`);
  }
  return response.json();
}

export async function fetchModels(): Promise<ModelInfo[]> {
  const response = await fetch(`${API_BASE}/models`);
  const data = await handleResponse<ModelsResponse>(response);
  return data.models;
}

export async function optimizeWorkload(request: OptimizeRequest): Promise<OptimizeResponse> {
  const response = await fetch(`${API_BASE}/optimize`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });
  return handleResponse<OptimizeResponse>(response);
}

export async function parseIntake(request: IntakeParseRequest): Promise<IntakeParseResponse> {
  const response = await fetch(`${API_BASE}/intake/parse`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });
  return handleResponse<IntakeParseResponse>(response);
}

// Helper to get models for a specific provider
export function getModelsForProvider(models: ModelInfo[], providerId: string): ModelInfo[] {
  return models.filter((m) => m.provider_id === providerId);
}

// Helper to get model by ID
export function getModelById(models: ModelInfo[], providerId: string, modelId: string): ModelInfo | undefined {
  return models.find((m) => m.provider_id === providerId && m.model_id === modelId);
}

// Format currency
export function formatCurrency(amount: number | string | null | undefined): string {
  if (amount === null || amount === undefined || !isFinite(Number(amount))) {
    return "—";
  }
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(amount));
}

// Format number with commas
export function formatNumber(num: string): string {
  return new Intl.NumberFormat("en-US").format(Number(num));
}

// Report API functions
export async function saveReport(request: ReportCreate): Promise<Report> {
  const response = await fetch(`${API_BASE}/reports`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });
  return handleResponse<Report>(response);
}

export async function getReport(reportId: string): Promise<Report> {
  const response = await fetch(`${API_BASE}/reports/${reportId}`);
  return handleResponse<Report>(response);
}

// Lead capture API functions
export async function submitLead(request: LeadCreate): Promise<Lead> {
  const response = await fetch(`${API_BASE}/leads`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });
  return handleResponse<Lead>(response);
}

// Price Drop Alert API functions
export async function submitPriceDropAlert(
  request: PriceDropAlertCreate
): Promise<PriceDropAlert> {
  const response = await fetch(`${API_BASE}/price-drop-alerts`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });
  return handleResponse<PriceDropAlert>(response);
}

// Public report API functions
export async function getPublicReport(token: string): Promise<PublicReportResponse> {
  const response = await fetch(`${API_BASE}/reports/public/${token}`);
  return handleResponse<PublicReportResponse>(response);
}
