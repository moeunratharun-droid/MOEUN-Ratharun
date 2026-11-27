from __future__ import annotations

import re
import sympy as sp
from sympy.parsing.latex import parse_latex
from typing import Any

from app.solvers.rational_equation import solve_rational_equation
from app.solvers.quadratic_inequality import solve_quadratic_inequality

_INEQ_PATTERN = re.compile(r"(\\leq|\\le|<=|\\geq|\\ge|>=|<|>)")

_OP_NORMALIZE = {
    "<=": r"\le",
    r"\leq": r"\le",
    r"\le": r"\le",
    ">=": r"\ge",
    r"\geq": r"\ge",
    r"\ge": r"\ge",
    "<": "<",
    ">": ">",
}


def _has_variable_denominator(expr: sp.Expr, var: sp.Symbol) -> bool:
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.Pow) and node.exp.is_number and node.exp < 0:
            if node.base.has(var):
                return True
    return False


def _rubric_tip_for_step(problem_type: str, title_km: str) -> str | None:
    if "លក្ខខណ្ឌកំណត់" in title_km:
        return "ត្រូវសរសេរលក្ខខណ្ឌកំណត់ជានិច្ចមុនបំបាត់ភាគបែង បើមិនដូច្នោះទេអាចបាត់ពិន្ទុ ឬយកច្រឡំឫសមិនពិត។"
    if "ផ្ទៀងផ្ទាត់" in title_km:
        return "ត្រូវសរសេរ «យក» ឬ «មិនយក» នៅក្រោយឫសនីមួយៗឱ្យច្បាស់តាមលក្ខខណ្ឌកំណត់។"
    if "តារាងសញ្ញា" in title_km:
        return "ពិនិត្យសញ្ញាមេគុណ a ឱ្យច្បាស់៖ ក្នុងចន្លោះឫសផ្ទុយពី a និងក្រៅចន្លោះឫសដូច a។"
    if problem_type == "quadratic_inequality" and "សំណុំចម្លើយ" in title_km:
        return "ប្រយ័ត្នវង់ក្រចក៖ សញ្ញា < ឬ > ប្រើ ( ) ចំណែក ≤ ឬ ≥ ប្រើ [ ]។"
    return None


def _adapt_for_exam_paper(result: dict[str, Any]) -> dict[str, Any]:
    problem_type = result["problem_type"]
    final_latex = result.get("final_answer_latex", "")

    if problem_type == "rational_equation":
        opening_km = "ដោះស្រាយសមីការសនិទាន៖"
        if final_latex == r"S = \varnothing":
            conclusion_km = "ដូច្នេះ សមីការគ្មានឫសទេ៖"
        elif r"\mathbb{R}" in final_latex:
            conclusion_km = "ដូច្នេះ សំណុំចម្លើយនៃសមីការគឺ៖"
        else:
            conclusion_km = "ដូច្នេះ ឫសនៃសមីការគឺ៖"
    else:
        opening_km = "ដោះស្រាយវិសមីការដឺក្រេទី២៖"
        conclusion_km = (
            "ដូច្នេះ វិសមីការគ្មានចម្លើយទេ៖"
            if final_latex == r"S = \varnothing"
            else "ដូច្នេះ សំណុំចម្លើយនៃវិសមីការគឺ៖"
        )

    adapted_steps: list[dict[str, Any]] = []
    for idx, step in enumerate(result.get("steps", []), start=1):
        title_km = step.get("title_km", "")
        latex = step.get("latex", "")
        adapted_steps.append(
            {
                **step,
                "id": idx,
                "exam_text_km": step.get("exam_text_km", title_km),
                "math_latex": step.get("math_latex", latex),
                "sub_steps_latex": step.get("sub_steps_latex", []),
                "rubric_tip_km": step.get("rubric_tip_km")
                or _rubric_tip_for_step(problem_type, title_km),
            }
        )

    return {
        **result,
        "normalized_latex": result.get("input_latex", ""),
        "opening_km": opening_km,
        "conclusion_km": conclusion_km,
        "steps": adapted_steps,
    }


def try_solve_wave2(raw_latex: str) -> dict[str, Any] | None:
    cleaned = raw_latex.strip()

    # 1. Quadratic Inequality
    ineq_matches = list(_INEQ_PATTERN.finditer(cleaned))
    if len(ineq_matches) == 1:
        m = ineq_matches[0]
        op = _OP_NORMALIZE[m.group(1)]
        lhs_str = cleaned[: m.start()].strip()
        rhs_str = cleaned[m.end() :].strip()
        if not lhs_str or not rhs_str:
            raise ValueError("Invalid inequality syntax")
        lhs_expr = parse_latex(lhs_str).doit()
        rhs_expr = parse_latex(rhs_str).doit()
        free_syms = sorted(list((lhs_expr - rhs_expr).free_symbols), key=lambda s: s.name)
        if len(free_syms) != 1:
            return None
        var = free_syms[0]
        if _has_variable_denominator(lhs_expr, var) or _has_variable_denominator(rhs_expr, var):
            return None
        poly_expr = sp.expand(lhs_expr - rhs_expr)
        if poly_expr.is_polynomial(var) and sp.Poly(poly_expr, var).degree() == 2:
            return _adapt_for_exam_paper(
                solve_quadratic_inequality(lhs_expr, rhs_expr, op, var, raw_latex)
            )
        return None

    # 2. Rational Equation (single '=' with variable in at least one denominator)
    if "=" in cleaned and ";" not in cleaned and r"\begin{cases}" not in cleaned:
        parts = cleaned.split("=")
        if len(parts) != 2:
            return None
        lhs_expr = parse_latex(parts[0].strip()).doit()
        rhs_expr = parse_latex(parts[1].strip()).doit()
        free_syms = sorted(list((lhs_expr - rhs_expr).free_symbols), key=lambda s: s.name)
        if len(free_syms) != 1:
            return None
        var = free_syms[0]
        if _has_variable_denominator(lhs_expr, var) or _has_variable_denominator(rhs_expr, var):
            return _adapt_for_exam_paper(
                solve_rational_equation(lhs_expr, rhs_expr, var, raw_latex)
            )

    return None