from enum import Enum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ErrorCode(str, Enum):
    INVALID_LATEX = "INVALID_LATEX"
    UNSUPPORTED_PROBLEM = "UNSUPPORTED_PROBLEM"
    SOLVER_MISMATCH = "SOLVER_MISMATCH"
    INVALID_IMAGE = "INVALID_IMAGE"
    SCAN_FAILED = "SCAN_FAILED"
    SCAN_CONFIG_ERROR = "SCAN_CONFIG_ERROR"
    UNREADABLE_MATH = "UNREADABLE_MATH"


class RichSegment(BaseModel):
    type: Literal["text", "math"]
    value: str


class SolveRequest(BaseModel):
    latex: str = Field(..., min_length=1)


class SignTableData(BaseModel):
    variable: str
    expression_latex: str
    x_points: list[str]
    intervals: list[str]
    root_markers: list[str]
    a_sign: Literal["+", "-"]


class SolutionStep(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: int
    exam_text_km: str | None = None
    exam_text_segments: list[RichSegment] = Field(default_factory=list)
    math_latex: str | None = None
    explanation_km: str
    explanation_segments: list[RichSegment] = Field(default_factory=list)
    sub_steps_latex: list[str] = Field(default_factory=list)
    rubric_tip_km: str | None = None
    rubric_tip_segments: list[RichSegment] = Field(default_factory=list)
    has_sign_table: bool = False


class SolveResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    problem_type: Literal[
        "quadratic_equation",
        "linear_equation",
        "linear_system",
        "polynomial",
        "rational_equation",
        "quadratic_inequality",
        "limit",
        "derivative",
    ] = "quadratic_equation"
    method: Literal[
        "delta",
        "delta_prime",
        "linear_balance",
        "substitution",
        "elimination",
        "expand",
        "factor",
        "rational_linear",
        "rational_quadratic_delta",
        "rational_quadratic_delta_prime",
        "rational_factor",
        "rational_identity",
        "rational_contradiction",
        "sign_table_delta",
        "sign_table_delta_prime",
        "limit_direct",
        "limit_indeterminate_factor",
        "limit_indeterminate_conjugate",
        "limit_infinity_rational",
        "limit_one_sided",
        "derivative_power_sum",
        "derivative_product",
        "derivative_quotient",
        "derivative_chain",
    ]
    opening_km: str = "ដោះស្រាយសមីការ៖"
    opening_segments: list[RichSegment] = Field(default_factory=list)
    understood_latex: str | None = None
    normalized_latex: str
    steps: list[SolutionStep]
    conclusion_km: str
    conclusion_segments: list[RichSegment] = Field(default_factory=list)
    final_answer_latex: str | None = None
    sign_table: SignTableData | None = None
    warning_km: str | None = None
    warning_segments: list[RichSegment] = Field(default_factory=list)


class ScanResponse(BaseModel):
    latex: str
    confidence: Literal["high", "medium", "low"]
    notes_km: str = ""


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    error_code: ErrorCode
    status: str | None = None
    message_km: str
    message_segments: list[RichSegment] = Field(default_factory=list)