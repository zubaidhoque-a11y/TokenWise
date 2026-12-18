# Workload and Optimization Schemas
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
from decimal import Decimal


class ProviderId(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    MISTRAL = "mistral"
    DEEPSEEK = "deepseek"
    GROQ = "groq"


class TaskType(str, Enum):
    CHAT = "chat"
    CLASSIFICATION = "classification"
    SUMMARIZATION = "summarization"
    CODE_GENERATION = "code_generation"
    RAG_QA = "rag_qa"
    AGENTIC = "agentic"


class QualityRequirement(str, Enum):
    MUST_STAY_FRONTIER = "must_stay_frontier"
    GOOD_ENOUGH = "good_enough"
    CHEAPEST_THAT_WORKS = "cheapest_that_works"


class ModelTier(str, Enum):
    FRONTIER = "frontier"
    MID = "mid"
    ECONOMICAL = "economical"


class WorkloadItem(BaseModel):
    provider_id: ProviderId
    model_id: str
    monthly_requests: int = Field(ge=0)
    average_input_tokens: int = Field(ge=0)
    average_output_tokens: int = Field(ge=0)
    task_type: TaskType
    quality_requirement: QualityRequirement
    repeated_prefix_share: int = Field(ge=0, le=100)
    batch_eligible_share: int = Field(ge=0, le=100)

    @field_validator("monthly_requests", "average_input_tokens", "average_output_tokens")
    @classmethod
    def validate_non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("Value must be non-negative")
        return v


class OptimizeRequest(BaseModel):
    workloads: List[WorkloadItem] = Field(min_length=1)


# AI Intake Schemas
class IntakeWorkloadItem(BaseModel):
    """Workload item as extracted by AI (may have optional fields for review)."""
    provider: str
    model: str
    monthly_requests: Optional[int] = Field(default=None, ge=0)
    avg_input_tokens: Optional[int] = Field(default=None, ge=0)
    avg_output_tokens: Optional[int] = Field(default=None, ge=0)
    task_type: str
    quality_requirement: str
    repeated_prefix_percentage: int = Field(default=0, ge=0, le=100)
    batch_eligible_percentage: int = Field(default=0, ge=0, le=100)
    inferred_fields: List[str] = Field(default_factory=list)
    needs_confirmation: List[str] = Field(default_factory=list)

    @field_validator("monthly_requests", "avg_input_tokens", "avg_output_tokens")
    @classmethod
    def validate_non_negative(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v < 0:
            raise ValueError("Value must be non-negative")
        return v


class IntakeParseRequest(BaseModel):
    description: str = Field(min_length=10, max_length=5000)
    provider_preference: Optional[str] = None


class IntakeParseResponse(BaseModel):
    workloads: List[IntakeWorkloadItem]
    missing_information: List[str]
    assumptions: List[str]
    requires_user_review: bool


class ModelInfo(BaseModel):
    provider_id: str
    provider_name: str
    model_id: str
    display_name: str
    tier: str
    supported_tasks: List[str]
    input_price_per_million: float
    output_price_per_million: float
    cache_read_price_per_million: Optional[float] = None
    cache_write_price_per_million: Optional[float] = None
    batch_supported: bool
    batch_discount: Optional[float] = None
    source_url: str
    verified_at: str


class ModelsResponse(BaseModel):
    models: List[ModelInfo]


class CostBreakdown(BaseModel):
    input_token_cost: Decimal
    output_token_cost: Decimal
    total_monthly_cost: Decimal
    total_annual_cost: Decimal


class OptimizationLever(BaseModel):
    name: str
    description: str
    monthly_savings: Decimal
    percentage_savings: float
    assumptions: List[str]


class WorkloadOptimizationResult(BaseModel):
    workload_index: int
    current_model: str
    recommended_model: str
    current_cost: CostBreakdown
    recommended_cost: CostBreakdown
    monthly_savings: Decimal
    annual_savings: Decimal
    recommendation_reason: str
    alternative_models: List[dict]
    lever_breakdown: List[OptimizationLever]


class OptimizeResponse(BaseModel):
    current_monthly_total: Decimal
    recommended_monthly_total: Decimal
    monthly_savings: Decimal
    annual_savings: Decimal
    workload_results: List[WorkloadOptimizationResult]
    assumptions: List[str]
    pricing_sources: List[str]


class ErrorResponse(BaseModel):
    detail: str


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
