import { CategoryDef, MathKeyDef } from "./types";

export const CATEGORIES: CategoryDef[] = [
  {
    id: "basic",
    line1: "+ −",
    line2: "× ÷",
    keys: [
      // Row 1 (Left 2 cols)
      {
        id: "basic-paren",
        label: "(□)",
        symbolKind: "parenBox",
        insertLatex: "(#0)",
        ariaLabel: "Parentheses",
        variants: [
          { label: "( )", insertLatex: "(#0)" },
          { label: "[ ]", insertLatex: "[#0]" },
          { label: "{ }", insertLatex: "\\{#0\\}" },
          { label: "|□|", insertLatex: "|#0|" },
          { label: ",", insertLatex: "," },
        ],
      },
      {
        id: "basic-gt",
        label: ">",
        insertLatex: ">",
        ariaLabel: "Greater than",
        variants: [
          { label: ">", insertLatex: ">" },
          { label: "≥", insertLatex: "\\ge" },
          { label: "<", insertLatex: "<" },
          { label: "≤", insertLatex: "\\le" },
          { label: ",", insertLatex: "," },
          { label: "≠", insertLatex: "\\neq" },
        ],
      },
      // Row 2 (Left 2 cols)
      {
        id: "basic-frac",
        label: "□/□",
        symbolKind: "fraction",
        insertLatex: "\\frac{#0}{#?}",
        ariaLabel: "Fraction",
        variants: [
          { label: "a/b", insertLatex: "\\frac{#0}{#?}" },
          { label: "x/y", insertLatex: "\\frac{x}{y}" },
          { label: "1/x", insertLatex: "\\frac{1}{x}" },
        ],
      },
      {
        id: "basic-sqrt",
        label: "√□",
        symbolKind: "sqrt",
        insertLatex: "\\sqrt{#0}",
        ariaLabel: "Square root",
        variants: [
          { label: "√□", insertLatex: "\\sqrt{#0}" },
          { label: "∛□", insertLatex: "\\sqrt[3]{#0}" },
          { label: "ⁿ√□", insertLatex: "\\sqrt[#?]{#0}" },
        ],
      },
      // Row 3 (Left 2 cols)
      {
        id: "basic-sq",
        label: "□²",
        symbolKind: "square",
        insertLatex: "^{2}",
        ariaLabel: "Square",
        variants: [
          { label: "□²", insertLatex: "^{2}" },
          { label: "□³", insertLatex: "^{3}" },
          { label: "□ⁿ", insertLatex: "^{#0}" },
          { label: "□ₙ", insertLatex: "_{#0}" },
        ],
      },
      {
        id: "basic-x",
        label: "x",
        insertLatex: "x",
        ariaLabel: "Variable x",
        variants: [
          { label: "x", insertLatex: "x" },
          { label: "y", insertLatex: "y" },
          { label: "z", insertLatex: "z" },
          { label: "t", insertLatex: "t" },
          { label: "n", insertLatex: "n" },
        ],
      },
      // Row 4 (Left 2 cols)
      {
        id: "basic-pi",
        label: "π",
        insertLatex: "\\pi",
        ariaLabel: "Pi",
        variants: [
          { label: "π", insertLatex: "\\pi" },
          { label: "e", insertLatex: "e" },
          { label: "θ", insertLatex: "\\theta" },
          { label: "∞", insertLatex: "\\infty" },
        ],
      },
      {
        id: "basic-percent",
        label: "%",
        insertLatex: "\\%",
        ariaLabel: "Percent",
      },
    ],
  },
  {
    id: "functions",
    line1: "f(x) e",
    line2: "log ln",
    keys: [
      {
        id: "fn-fx",
        label: "f(x)",
        insertLatex: "f(x)",
        variants: [
          { label: "f(x)", insertLatex: "f(x)" },
          { label: "g(x)", insertLatex: "g(x)" },
          { label: "f'(x)", insertLatex: "f'(x)" },
        ],
      },
      {
        id: "fn-exp",
        label: "eˣ",
        insertLatex: "e^{#0}",
        variants: [
          { label: "eˣ", insertLatex: "e^{#0}" },
          { label: "e", insertLatex: "e" },
          { label: "10ˣ", insertLatex: "10^{#0}" },
        ],
      },
      {
        id: "fn-ln",
        label: "ln",
        insertLatex: "\\ln(#0)",
        variants: [
          { label: "ln(x)", insertLatex: "\\ln(#0)" },
          { label: "ln|x|", insertLatex: "\\ln|#0|" },
        ],
      },
      {
        id: "fn-log",
        label: "log",
        insertLatex: "\\log(#0)",
        variants: [
          { label: "log", insertLatex: "\\log(#0)" },
          { label: "logₐ", insertLatex: "\\log_{#?}(#0)" },
          { label: "log₂", insertLatex: "\\log_{2}(#0)" },
        ],
      },
      {
        id: "fn-abs",
        label: "|x|",
        insertLatex: "|#0|",
      },
      {
        id: "fn-pow",
        label: "xⁿ",
        insertLatex: "^{#0}",
      },
      {
        id: "fn-cases",
        label: "{ }",
        insertLatex: "\\begin{cases} #0 \\\\ #? \\end{cases}",
      },
      {
        id: "fn-arrow",
        label: "→",
        insertLatex: "\\to",
      },
    ],
  },
  {
    id: "trig",
    line1: "sin cos",
    line2: "tan cot",
    keys: [
      {
        id: "trig-sin",
        label: "sin",
        insertLatex: "\\sin(#0)",
        variants: [
          { label: "sin", insertLatex: "\\sin(#0)" },
          { label: "sin²", insertLatex: "\\sin^{2}(#0)" },
          { label: "arcsin", insertLatex: "\\arcsin(#0)" },
        ],
      },
      {
        id: "trig-cos",
        label: "cos",
        insertLatex: "\\cos(#0)",
        variants: [
          { label: "cos", insertLatex: "\\cos(#0)" },
          { label: "cos²", insertLatex: "\\cos^{2}(#0)" },
          { label: "arccos", insertLatex: "\\arccos(#0)" },
        ],
      },
      {
        id: "trig-tan",
        label: "tan",
        insertLatex: "\\tan(#0)",
        variants: [
          { label: "tan", insertLatex: "\\tan(#0)" },
          { label: "tan²", insertLatex: "\\tan^{2}(#0)" },
          { label: "arctan", insertLatex: "\\arctan(#0)" },
        ],
      },
      {
        id: "trig-cot",
        label: "cot",
        insertLatex: "\\cot(#0)",
        variants: [
          { label: "cot", insertLatex: "\\cot(#0)" },
          { label: "sec", insertLatex: "\\sec(#0)" },
          { label: "csc", insertLatex: "\\csc(#0)" },
        ],
      },
      {
        id: "trig-pi",
        label: "π",
        insertLatex: "\\pi",
        variants: [
          { label: "π", insertLatex: "\\pi" },
          { label: "π/2", insertLatex: "\\frac{\\pi}{2}" },
          { label: "π/3", insertLatex: "\\frac{\\pi}{3}" },
          { label: "π/4", insertLatex: "\\frac{\\pi}{4}" },
          { label: "π/6", insertLatex: "\\frac{\\pi}{6}" },
        ],
      },
      {
        id: "trig-theta",
        label: "θ",
        insertLatex: "\\theta",
        variants: [
          { label: "θ", insertLatex: "\\theta" },
          { label: "α", insertLatex: "\\alpha" },
          { label: "β", insertLatex: "\\beta" },
        ],
      },
      {
        id: "trig-deg",
        label: "°",
        insertLatex: "^{\\circ}",
      },
      {
        id: "trig-paren",
        label: "(□)",
        symbolKind: "parenBox",
        insertLatex: "(#0)",
      },
    ],
  },
  {
    id: "calculus",
    line1: "lim dx",
    line2: "∫ Σ ∞",
    keys: [
      {
        id: "calc-lim",
        label: "lim",
        insertLatex: "\\lim_{x \\to #0}",
        variants: [
          { label: "lim x→a", insertLatex: "\\lim_{x \\to #0}" },
          { label: "lim x→0", insertLatex: "\\lim_{x \\to 0}" },
          { label: "lim x→+∞", insertLatex: "\\lim_{x \\to +\\infty}" },
          { label: "lim x→-∞", insertLatex: "\\lim_{x \\to -\\infty}" },
          { label: "lim x→a⁺", insertLatex: "\\lim_{x \\to #0^{+}}" },
          { label: "lim x→a⁻", insertLatex: "\\lim_{x \\to #0^{-}}" },
        ],
      },
      {
        id: "calc-ddx",
        label: "d/dx",
        insertLatex: "\\frac{d}{dx}(#0)",
        variants: [
          { label: "d/dx", insertLatex: "\\frac{d}{dx}(#0)" },
          { label: "f'(x)", insertLatex: "f'(x)" },
          { label: "(u)'", insertLatex: "\\left(#0\\right)'" },
        ],
      },
      {
        id: "calc-int",
        label: "∫",
        insertLatex: "\\int #0 \\, dx",
        variants: [
          { label: "∫ dx", insertLatex: "\\int #0 \\, dx" },
          { label: "∫ₐᵇ", insertLatex: "\\int_{#0}^{#?} #? \\, dx" },
        ],
      },
      {
        id: "calc-sum",
        label: "Σ",
        insertLatex: "\\sum_{n=1}^{#0}",
        variants: [
          { label: "Σ", insertLatex: "\\sum_{n=1}^{#0}" },
          { label: "∏", insertLatex: "\\prod_{n=1}^{#0}" },
        ],
      },
      {
        id: "calc-inf",
        label: "∞",
        insertLatex: "\\infty",
        variants: [
          { label: "+∞", insertLatex: "+\\infty" },
          { label: "-∞", insertLatex: "-\\infty" },
          { label: "∞", insertLatex: "\\infty" },
        ],
      },
      {
        id: "calc-to",
        label: "→",
        insertLatex: "\\to",
      },
      {
        id: "calc-prime",
        label: "f'",
        insertLatex: "'",
      },
      {
        id: "calc-dx",
        label: "dx",
        insertLatex: "dx",
      },
    ],
  },
];

/** 4 rows x 3 columns = 12 numpad keys (right 3 center columns, light grey) */
export const NUMPAD_KEYS: MathKeyDef[] = [
  { id: "num-7", label: "7", khmerLabel: "៧", insertLatex: "7", tone: "numpad" },
  { id: "num-8", label: "8", khmerLabel: "៨", insertLatex: "8", tone: "numpad" },
  { id: "num-9", label: "9", khmerLabel: "៩", insertLatex: "9", tone: "numpad" },
  { id: "num-4", label: "4", khmerLabel: "៤", insertLatex: "4", tone: "numpad" },
  { id: "num-5", label: "5", khmerLabel: "៥", insertLatex: "5", tone: "numpad" },
  { id: "num-6", label: "6", khmerLabel: "៦", insertLatex: "6", tone: "numpad" },
  { id: "num-1", label: "1", khmerLabel: "១", insertLatex: "1", tone: "numpad" },
  { id: "num-2", label: "2", khmerLabel: "២", insertLatex: "2", tone: "numpad" },
  { id: "num-3", label: "3", khmerLabel: "៣", insertLatex: "3", tone: "numpad" },
  { id: "num-0", label: "0", khmerLabel: "០", insertLatex: "0", tone: "numpad" },
  {
    id: "num-dot",
    label: ".",
    insertLatex: ".",
    tone: "numpad",
    variants: [
      { label: ".", insertLatex: "." },
      { label: ",", insertLatex: "," },
    ],
  },
  { id: "num-eq", label: "=", insertLatex: "=", tone: "numpad" },
];

/** Far-right operator column (top to bottom: ÷ × − +) */
export const OPERATOR_KEYS: MathKeyDef[] = [
  { id: "op-div", label: "÷", insertLatex: "\\div", tone: "operator", ariaLabel: "Divide" },
  { id: "op-mul", label: "×", insertLatex: "\\times", tone: "operator", ariaLabel: "Multiply" },
  { id: "op-sub", label: "−", insertLatex: "-", tone: "operator", ariaLabel: "Subtract" },
  { id: "op-add", label: "+", insertLatex: "+", tone: "operator", ariaLabel: "Add" },
];