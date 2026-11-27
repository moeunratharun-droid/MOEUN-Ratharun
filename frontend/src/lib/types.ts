export interface RichSegment {
  type: "text" | "math";
  value: string;
}

export interface SolutionStep {
  id: number;
  exam_text_km: string | null;
  exam_text_segments?: RichSegment[];
  math_latex: string | null;
  explanation_km: string;
  explanation_segments?: RichSegment[];
  sub_steps_latex: string[];
  rubric_tip_km: string | null;
  rubric_tip_segments?: RichSegment[];
  has_sign_table?: boolean;
}

export interface SolveResponse {
  problem_type: ProblemType;
  method: SolverMethod;
  opening_km: string;
  opening_segments?: RichSegment[];
  normalized_latex: string;
  steps: SolutionStep[];
  conclusion_km: string;
  conclusion_segments?: RichSegment[];
  final_answer_latex: string | null;
  sign_table?: SignTableData | null;
  warning_km?: string | null;
  warning_segments?: RichSegment[];
}

export interface ErrorResponse {
  error_code: SolverErrorCode;
  message_km: string;
  message_segments?: RichSegment[];
}