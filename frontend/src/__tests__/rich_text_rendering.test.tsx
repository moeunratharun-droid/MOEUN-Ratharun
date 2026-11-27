import React from "react";
import { fireEvent, render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ExamPaper } from "../components/ExamPaper";
import { SolveResponse } from "../lib/types";

const RAW_LATEX_CMD_RE =
  /\\(frac|pi|sqrt|cdot|left|right|tan|sin|cos|Delta|lim|to|infty|le|ge|neq)\b/;

function getVisibleRenderedText(container: HTMLElement): string {
  const clone = container.cloneNode(true) as HTMLElement;
  clone.querySelectorAll(".katex-mathml").forEach((el) => el.remove());
  return clone.textContent ?? "";
}

const ALL_SOLVER_FIXTURES: SolveResponse[] = [
  // 1. Linear Equation
  {
    problem_type: "linear_equation",
    method: "linear_balance",
    opening_km: "ដោះស្រាយសមីការ៖",
    opening_segments: [{ type: "text", value: "ដោះស្រាយសមីការ៖" }],
    normalized_latex: "2x - 6 = 0",
    steps: [
      {
        id: 1,
        exam_text_km: "បោះតួថេរទៅអង្គទី២៖",
        exam_text_segments: [{ type: "text", value: "បោះតួថេរទៅអង្គទី២៖" }],
        math_latex: "2x = 6 \\Rightarrow x = 3",
        explanation_km: "ចែកអង្គទាំងពីរនឹង 2 ដើម្បីរក x = 3 ។",
        explanation_segments: [
          { type: "text", value: "ចែកអង្គទាំងពីរនឹង " },
          { type: "math", value: "2" },
          { type: "text", value: " ដើម្បីរក " },
          { type: "math", value: "x = 3" },
          { type: "text", value: " ។" },
        ],
        sub_steps_latex: [],
        rubric_tip_km: null,
        rubric_tip_segments: [],
      },
    ],
    conclusion_km: "ដូច្នេះ សមីការមានឫស៖",
    conclusion_segments: [{ type: "text", value: "ដូច្នេះ សមីការមានឫស៖" }],
    final_answer_latex: "x = 3",
  },
  // 2. Quadratic Equation
  {
    problem_type: "quadratic_equation",
    method: "delta",
    opening_km: "ដោះស្រាយសមីការ៖",
    opening_segments: [{ type: "text", value: "ដោះស្រាយសមីការ៖" }],
    normalized_latex: "x^2 - 5x + 6 = 0",
    steps: [
      {
        id: 1,
        exam_text_km: "គណនា Δ = b^2 - 4ac ៖",
        exam_text_segments: [
          { type: "text", value: "គណនា " },
          { type: "math", value: "\\Delta = b^2 - 4ac" },
          { type: "text", value: " ៖" },
        ],
        math_latex: "\\Delta = (-5)^2 - 4(1)(6) = 1 > 0",
        explanation_km: "ដោយ Δ > 0 សមីការមានឫសពីរផ្សេងគ្នា៖",
        explanation_segments: [
          { type: "text", value: "ដោយ " },
          { type: "math", value: "\\Delta > 0" },
          { type: "text", value: " សមីការមានឫសពីរផ្សេងគ្នា៖" },
        ],
        sub_steps_latex: [],
        rubric_tip_km: "ប្រើរូបមន្តឫស",
        rubric_tip_segments: [
          { type: "text", value: "ប្រើរូបមន្ត " },
          { type: "math", value: "x = \\frac{-b \\pm \\sqrt{\\Delta}}{2a}" },
        ],
      },
    ],
    conclusion_km: "ដូច្នេះ សមីការមានឫស៖",
    conclusion_segments: [{ type: "text", value: "ដូច្នេះ សមីការមានឫស៖" }],
    final_answer_latex: "x_1 = 2, \\quad x_2 = 3",
  },
  // 3. Linear System
  {
    problem_type: "linear_system",
    method: "elimination",
    opening_km: "ដោះស្រាយប្រព័ន្ធសមីការ៖",
    opening_segments: [{ type: "text", value: "ដោះស្រាយប្រព័ន្ធសមីការ៖" }],
    normalized_latex: "\\begin{cases} x + y = 5 \\\\ x - y = 1 \\end{cases}",
    steps: [
      {
        id: 1,
        exam_text_km: "បូកសមីការទាំងពីរអង្គនឹងអង្គ៖",
        exam_text_segments: [{ type: "text", value: "បូកសមីការទាំងពីរអង្គនឹងអង្គ៖" }],
        math_latex: "2x = 6 \\Rightarrow x = 3, \\; y = 2",
        explanation_km: "បំបាត់អថេរ y ដើម្បីរក x = 3 រួចជំនួសរក y = 2 ។",
        explanation_segments: [
          { type: "text", value: "បំបាត់អថេរ " },
          { type: "math", value: "y" },
          { type: "text", value: " ដើម្បីរក " },
          { type: "math", value: "x = 3" },
          { type: "text", value: " រួចជំនួសរក " },
          { type: "math", value: "y = 2" },
          { type: "text", value: " ។" },
        ],
        sub_steps_latex: [],
        rubric_tip_km: null,
        rubric_tip_segments: [],
      },
    ],
    conclusion_km: "ដូច្នេះ ប្រព័ន្ធសមីការមានចម្លើយ៖",
    conclusion_segments: [{ type: "text", value: "ដូច្នេះ ប្រព័ន្ធសមីការមានចម្លើយ៖" }],
    final_answer_latex: "(x, y) = (3, 2)",
  },
  // 4. Polynomial
  {
    problem_type: "polynomial",
    method: "expand",
    opening_km: "ពន្លាត និងបង្រួមកន្សោម៖",
    opening_segments: [{ type: "text", value: "ពន្លាត និងបង្រួមកន្សោម៖" }],
    normalized_latex: "(x + 2)^2 - 4",
    steps: [
      {
        id: 1,
        exam_text_km: "ប្រើរូបមន្តពន្លាត៖",
        exam_text_segments: [
          { type: "text", value: "ប្រើរូបមន្ត " },
          { type: "math", value: "(a + b)^2 = a^2 + 2ab + b^2" },
          { type: "text", value: " ៖" },
        ],
        math_latex: "= x^2 + 4x + 4 - 4 = x^2 + 4x",
        explanation_km: "បង្រួមតួដូចគ្នា 4 - 4 = 0 ។",
        explanation_segments: [
          { type: "text", value: "បង្រួមតួដូចគ្នា " },
          { type: "math", value: "4 - 4 = 0" },
          { type: "text", value: " ។" },
        ],
        sub_steps_latex: [],
        rubric_tip_km: null,
        rubric_tip_segments: [],
      },
    ],
    conclusion_km: "ដូច្នេះ កន្សោមស្មើនឹង៖",
    conclusion_segments: [{ type: "text", value: "ដូច្នេះ កន្សោមស្មើនឹង៖" }],
    final_answer_latex: "x^2 + 4x",
  },
  // 5. Rational Equation
  {
    problem_type: "rational_equation",
    method: "rational_linear",
    opening_km: "ដោះស្រាយសមីការប្រភាគ៖",
    opening_segments: [{ type: "text", value: "ដោះស្រាយសមីការប្រភាគ៖" }],
    normalized_latex: "\\frac{2}{x - 1} = 4",
    steps: [
      {
        id: 1,
        exam_text_km: "លក្ខខណ្ឌកំណត់៖",
        exam_text_segments: [
          { type: "text", value: "លក្ខខណ្ឌកំណត់ " },
          { type: "math", value: "x - 1 \\neq 0 \\Rightarrow x \\neq 1" },
          { type: "text", value: " ៖" },
        ],
        math_latex: "2 = 4(x - 1) \\Rightarrow x = \\frac{3}{2}",
        explanation_km: "តម្លៃ x = 3/2 ផ្ទៀងផ្ទាត់លក្ខខណ្ឌ x ≠ 1 ។",
        explanation_segments: [
          { type: "text", value: "តម្លៃ " },
          { type: "math", value: "x = \\frac{3}{2}" },
          { type: "text", value: " ផ្ទៀងផ្ទាត់លក្ខខណ្ឌ " },
          { type: "math", value: "x \\neq 1" },
          { type: "text", value: " ។" },
        ],
        sub_steps_latex: [],
        rubric_tip_km: "ត្រូវរកលក្ខខណ្ឌភាគបែងខុសពីសូន្យជាមុនសិន។",
        rubric_tip_segments: [
          { type: "text", value: "ត្រូវរកលក្ខខណ្ឌភាគបែង " },
          { type: "math", value: "Q(x) \\neq 0" },
          { type: "text", value: " ជាមុនសិន។" },
        ],
      },
    ],
    conclusion_km: "ដូច្នេះ សមីការមានឫស៖",
    conclusion_segments: [{ type: "text", value: "ដូច្នេះ សមីការមានឫស៖" }],
    final_answer_latex: "x = \\frac{3}{2}",
  },
  // 6. Quadratic Inequality
  {
    problem_type: "quadratic_inequality",
    method: "sign_table_delta",
    opening_km: "ដោះស្រាយវិសមីការ៖",
    opening_segments: [{ type: "text", value: "ដោះស្រាយវិសមីការ៖" }],
    normalized_latex: "x^2 - 5x + 6 > 0",
    steps: [
      {
        id: 1,
        exam_text_km: "សិក្សាសញ្ញាត្រីធា៖",
        exam_text_segments: [
          { type: "text", value: "សិក្សាសញ្ញាត្រីធា " },
          { type: "math", value: "f(x) = x^2 - 5x + 6" },
          { type: "text", value: " ៖" },
        ],
        math_latex: "x \\in (-\\infty, 2) \\cup (3, +\\infty)",
        explanation_km: "យកចន្លោះដែលមានសញ្ញា + ។",
        explanation_segments: [
          { type: "text", value: "យកចន្លោះដែលមានសញ្ញា " },
          { type: "math", value: "+" },
          { type: "text", value: " ។" },
        ],
        sub_steps_latex: [],
        rubric_tip_km: null,
        rubric_tip_segments: [],
        has_sign_table: true,
      },
    ],
    sign_table: {
      variable: "x",
      expression_latex: "x^2 - 5x + 6",
      x_points: ["2", "3"],
      intervals: ["+", "-", "+"],
      root_markers: ["0", "0"],
      a_sign: "+",
    },
    conclusion_km: "ដូច្នេះ សំណុំចម្លើយនៃវិសមីការគឺ៖",
    conclusion_segments: [{ type: "text", value: "ដូច្នេះ សំណុំចម្លើយនៃវិសមីការគឺ៖" }],
    final_answer_latex: "S = (-\\infty, 2) \\cup (3, +\\infty)",
  },
  // 7. Limit (Regression: lim x->pi/2 (pi^2 - 4x^2) tan x = 4pi)
  {
    problem_type: "limit",
    method: "limit_indeterminate_factor",
    opening_km: "គណនាលីមីតខាងក្រោម៖",
    opening_segments: [{ type: "text", value: "គណនាលីមីតខាងក្រោម៖" }],
    normalized_latex: "\\lim_{x \\to \\frac{\\pi}{2}} (\\pi^2 - 4x^2)\\tan x",
    steps: [
      {
        id: 1,
        exam_text_km: "ពិនិត្យទម្រង់មិនកំណត់៖",
        exam_text_segments: [
          { type: "text", value: "ពិនិត្យទម្រង់មិនកំណត់ " },
          { type: "math", value: "0 \\cdot \\infty" },
          { type: "text", value: " ត្រង់ " },
          { type: "math", value: "x = \\frac{\\pi}{2}" },
          { type: "text", value: " ៖" },
        ],
        math_latex: "\\lim_{x \\to \\frac{\\pi}{2}} (\\pi^2 - 4x^2)\\tan x",
        explanation_km: "បំប្លែងទម្រង់",
        explanation_segments: [
          { type: "text", value: "បំប្លែង " },
          { type: "math", value: "\\tan x = \\frac{\\sin x}{\\cos x}" },
          { type: "text", value: " រួចប្រើរូបមន្ត " },
          { type: "math", value: "\\lim_{u \\to 0} \\frac{\\sin u}{u} = 1" },
          { type: "text", value: " ។" },
        ],
        sub_steps_latex: [],
        rubric_tip_km: "ប្រយ័ត្នបាត់ពិន្ទុ",
        rubric_tip_segments: [
          { type: "text", value: "ត្រូវបង្ហាញការបំប្លែង " },
          { type: "math", value: "\\tan x = \\frac{\\sin x}{\\cos x}" },
          { type: "text", value: " ឱ្យបានច្បាស់លាស់។" },
        ],
      },
    ],
    conclusion_km: "ដូច្នេះ តម្លៃលីមីតគឺ៖",
    conclusion_segments: [{ type: "text", value: "ដូច្នេះ តម្លៃលីមីតគឺ៖" }],
    final_answer_latex: "\\lim_{x \\to \\frac{\\pi}{2}} (\\pi^2 - 4x^2)\\tan x = 4\\pi",
  },
  // 8. Derivative
  {
    problem_type: "derivative",
    method: "derivative_power_sum",
    opening_km: "គណនាដេរីវេនៃអនុគមន៍៖",
    opening_segments: [{ type: "text", value: "គណនាដេរីវេនៃអនុគមន៍៖" }],
    normalized_latex: "f(x) = x^3 - 3x^2 + 2",
    steps: [
      {
        id: 1,
        exam_text_km: "អនុវត្តរូបមន្តដេរីវេស្វ័យគុណ៖",
        exam_text_segments: [
          { type: "text", value: "អនុវត្តរូបមន្ត " },
          { type: "math", value: "(x^n)' = n x^{n-1}" },
          { type: "text", value: " ៖" },
        ],
        math_latex: "f'(x) = 3x^2 - 6x",
        explanation_km: "ដេរីវេនៃចំនួនថេរ 2 ស្មើនឹង 0 ។",
        explanation_segments: [
          { type: "text", value: "ដេរីវេនៃចំនួនថេរ " },
          { type: "math", value: "2" },
          { type: "text", value: " ស្មើនឹង " },
          { type: "math", value: "0" },
          { type: "text", value: " ។" },
        ],
        sub_steps_latex: [],
        rubric_tip_km: null,
        rubric_tip_segments: [],
      },
    ],
    conclusion_km: "ដូច្នេះ ដេរីវេនៃអនុគមន៍គឺ៖",
    conclusion_segments: [{ type: "text", value: "ដូច្នេះ ដេរីវេនៃអនុគមន៍គឺ៖" }],
    final_answer_latex: "f'(x) = 3x^2 - 6x",
  },
];

describe("ExamPaper KaTeX & RichText rendering across all solver types", () => {
  it("produces zero .katex-error nodes and zero raw LaTeX backslashes in visible text", () => {
    for (const sol of ALL_SOLVER_FIXTURES) {
      const { container } = render(<ExamPaper solution={sol} />);
      // Expand every Coach & Rubric drawer before checking
      container.querySelectorAll("button").forEach((btn) => fireEvent.click(btn));

      const katexErrors = container.querySelectorAll(".katex-error");
      expect(
        katexErrors.length,
        `Found .katex-error in ${sol.problem_type}: ${katexErrors[0]?.getAttribute("title")}`
      ).toBe(0);

      const visibleText = getVisibleRenderedText(container);
      expect(visibleText).not.toMatch(RAW_LATEX_CMD_RE);
      expect(visibleText).not.toContain("= 0 = 0");
      expect(container.querySelectorAll(".katex").length).toBeGreaterThan(0);
    }
  });
});