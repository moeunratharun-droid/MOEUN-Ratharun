export type KeyboardCategoryId = "basic" | "functions" | "trig" | "calculus";

export interface KeyVariant {
  label: string;
  insertLatex: string;
  ariaLabel?: string;
}

export interface MathKeyDef {
  id: string;
  /** Visual label or multi-line / symbolic representation */
  label: string;
  /** Optional Khmer digit display override when Khmer numerals are toggled */
  khmerLabel?: string;
  /** Sub-type for custom symbolic rendering (e.g. fraction box, square root box, power box) */
  symbolKind?: "fraction" | "sqrt" | "square" | "parenBox" | "plain";
  /** LaTeX inserted via mathfield.insert(...) */
  insertLatex: string;
  /** Long-press variants (shows red dot in bottom-right corner when non-empty) */
  variants?: KeyVariant[];
  /** Visual column group styling */
  tone?: "symbol" | "numpad" | "operator";
  ariaLabel?: string;
}

export interface CategoryDef {
  id: KeyboardCategoryId;
  line1: string;
  line2: string;
  /** Symbol keys placed into the left 2 columns (8 keys per page, 4 rows x 2 cols) */
  keys: MathKeyDef[];
}

export interface HistoryEntry {
  id: string;
  latex: string;
  timestamp: number;
}

export interface TapDebugStats {
  pointerDown: number;
  inserted: number;
}