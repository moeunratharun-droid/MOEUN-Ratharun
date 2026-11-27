from __future__ import annotations

import re
from typing import Any

from app.solvers.limit_solver import solve_limit
from app.solvers.derivative_solver import solve_derivative

# Matches \frac{d}{dx}(expr) or \frac{d}{dx}\left(expr\right) or \frac{d}{dx}[expr]
_LEIBNIZ_RE = re.compile(
    r"^\\frac\{d\}\{d([a-zA-Z])\}\s*(?:\\left)?[\(\[\{](.+?)(?:\\right)?[\)\]\}]\s*$",
    re.DOTALL,
)

# Matches f(x) = expr; f'(x) or f(x) = expr, f'(x)
_FUNC_PRIME_RE = re.compile(
    r"^([a-zA-Z])\(([a-zA-Z])\)\s*=\s*(.+?)\s*[;,]\s*\1'\(\2\)\s*$",
    re.DOTALL,
)

# Matches \left(expr\right)' or (expr)'
_PRIME_WRAPPER_RE = re.compile(
    r"^(?:\\left)?\((.+)(?:\\right)?\)'\s*$",
    re.DOTALL,
)


def _normalize_mathlive_wave3(raw_latex: str) -> str:
    s = raw_latex.strip()
    s = s.replace(r"\operatorname{lim}", r"\lim")
    s = s.replace(r"^{\prime}", "'").replace(r"^\prime", "'")
    s = re.sub(r"\\to(?![a-zA-Z])", r"\\to ", s)
    return s


def _parse_limit_header(cleaned: str) -> tuple[str, str, str] | None:
    """Parse \\lim_{var \\to point} expr with nested braces like \\frac{\\pi}{2}."""
    m = re.match(r"^\\lim(?:\\limits)?_\{", cleaned)
    if not m:
        return None
    idx = m.end()
    depth = 1
    sub_chars: list[str] = []
    while idx < len(cleaned) and depth > 0:
        ch = cleaned[idx]
        if ch == "{":
            depth += 1
            sub_chars.append(ch)
        elif ch == "}":
            depth -= 1
            if depth > 0:
                sub_chars.append(ch)
        else:
            sub_chars.append(ch)
        idx += 1

    if depth != 0:
        return None

    sub_str = "".join(sub_chars).strip()
    expr_str = cleaned[idx:].strip()
    if not expr_str:
        return None

    m_arrow = re.match(
        r"^([a-zA-Z])\s*(?:\\to|\\rightarrow|->)\s*(.+)$",
        sub_str,
        re.DOTALL,
    )
    if not m_arrow:
        return None

    return m_arrow.group(1), m_arrow.group(2).strip(), expr_str


def _adapt_wave3_for_exam_paper(result: dict[str, Any]) -> dict[str, Any]:
    adapted_steps: list[dict[str, Any]] = []
    for idx, step in enumerate(result.get("steps", []), start=1):
        adapted_steps.append(
            {
                **step,
                "id": idx,
                "exam_text_km": step.get("exam_text_km", step.get("title_km", "")),
                "math_latex": step.get("math_latex", step.get("latex", "")),
                "sub_steps_latex": step.get("sub_steps_latex", []),
                "rubric_tip_km": step.get("rubric_tip_km"),
            }
        )
    return {
        **result,
        "steps": adapted_steps,
    }


def _strip_outer_parens(expr_str: str) -> str:
    s = expr_str.strip()
    if s.startswith(r"\left(") and s.endswith(r"\right)"):
        inner = s[6:-7]
        depth = 0
        for tok in re.findall(r"\\left\(|\\right\)|\(|\)", inner):
            if tok in (r"\left(", "("):
                depth += 1
            else:
                depth -= 1
                if depth < 0:
                    return s
        return inner.strip() if depth == 0 else s
    if s.startswith("(") and s.endswith(")"):
        depth = 0
        for i, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i < len(s) - 1:
                    return s
        return s[1:-1].strip() if depth == 0 else s
    return s


def try_solve_wave3(raw_latex: str) -> dict[str, Any] | None:
    cleaned = _normalize_mathlive_wave3(raw_latex)

    # 1. Limit problems: \lim_{x \to ...} ...
    if cleaned.startswith(r"\lim"):
        parsed_lim = _parse_limit_header(cleaned)
        if not parsed_lim:
            raise ValueError("Invalid limit syntax")
        var_name, raw_point, raw_expr = parsed_lim
        expr_latex = _strip_outer_parens(raw_expr)

        direction = ""
        if raw_point.endswith("^+"):
            direction = "+"
            raw_point = raw_point[:-2].strip()
        elif raw_point.endswith("^-"):
            direction = "-"
            raw_point = raw_point[:-2].strip()
        elif raw_point.endswith("^{+}"):
            direction = "+"
            raw_point = raw_point[:-4].strip()
        elif raw_point.endswith("^{-}"):
            direction = "-"
            raw_point = raw_point[:-4].strip()

        return _adapt_wave3_for_exam_paper(
            solve_limit(expr_latex, var_name, raw_point, direction, raw_latex)
        )

    # 2. Derivative: \frac{d}{dx}(...)
    m_leibniz = _LEIBNIZ_RE.match(cleaned)
    if m_leibniz:
        var_name = m_leibniz.group(1)
        expr_latex = m_leibniz.group(2).strip()
        return _adapt_wave3_for_exam_paper(
            solve_derivative(expr_latex, var_name, raw_latex, func_name="f")
        )

    # 3. Derivative: f(x) = ...; f'(x)
    m_func = _FUNC_PRIME_RE.match(cleaned)
    if m_func:
        func_name = m_func.group(1)
        var_name = m_func.group(2)
        expr_latex = m_func.group(3).strip()
        return _adapt_wave3_for_exam_paper(
            solve_derivative(expr_latex, var_name, raw_latex, func_name=func_name)
        )

    # 4. Derivative: ( ... )' or \left( ... \right)'
    m_prime = _PRIME_WRAPPER_RE.match(cleaned)
    if m_prime:
        expr_latex = m_prime.group(1).strip()
        return _adapt_wave3_for_exam_paper(
            solve_derivative(expr_latex, "x", raw_latex, func_name="f")
        )

    return None