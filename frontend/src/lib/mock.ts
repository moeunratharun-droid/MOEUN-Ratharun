import { ErrorResponse, SolveResponse } from "./types";

export interface SampleEquation {
  label_km: string;
  category_km: string;
  latex: string;
}

export const SAMPLE_EQUATIONS: SampleEquation[] = [
  {
    label_km: "ដឺក្រេទី១",
    category_km: "សមីការដឺក្រេទី១",
    latex: "3x + 5 = 2x - 1",
  },
  {
    label_km: "Δ > 0",
    category_km: "សមីការដឺក្រេទី២",
    latex: "x^2 - 5x + 6 = 0",
  },
  {
    label_km: "Δ' (b គូ)",
    category_km: "សមីការដឺក្រេទី២",
    latex: "x^2 - 4x + 4 = 0",
  },
  {
    label_km: "ប្រព័ន្ធ (ជំនួស)",
    category_km: "ប្រព័ន្ធសមីការ",
    latex: String.raw`\begin{cases} 2x + y = 5 \\ x - y = 1 \end{cases}`,
  },
  {
    label_km: "ប្រព័ន្ធ (បូកបំបាត់)",
    category_km: "ប្រព័ន្ធសមីការ",
    latex: String.raw`\begin{cases} 2x + 3y = 8 \\ 3x - 2y = -1 \end{cases}`,
  },
  {
    label_km: "ពន្លាតពហុធា",
    category_km: "ពហុធា",
    latex: "(2x - 3)^2",
  },
  {
    label_km: "ដាក់ជាកត្តា",
    category_km: "ពហុធា",
    latex: "2x^2 - 8",
  },
];

export function getMockSolution(latex: string): SolveResponse {
  const err: ErrorResponse = {
    error_code: "UNSUPPORTED_PROBLEM",
    message_km: "កំពុងដំណើរការក្នុងទម្រង់សាកល្បង (Mock) — សូមបើកម៉ាស៊ីនគណនា Backend។",
  };
  throw err;
}