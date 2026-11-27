from __future__ import annotations

import re
import sympy as sp
from sympy.parsing.latex import parse_latex
from typing import Any


def _normalize_sympy_expr(expr: sp.Expr, var: sp.Symbol) -> sp.Expr:
    if var.name != "e":
        e_sym = sp.Symbol("e")
        if expr.has(e_sym):
            expr = expr.subs(e_sym, sp.E)
    return expr


def _moeys_latex(expr: sp.Expr) -> str:
    if expr.is_polynomial() and len(expr.free_symbols) == 1:
        s = sp.latex(expr, order="lex")
    else:
        s = sp.latex(expr)
    s = re.sub(r"\\log\b", r"\\ln", s)
    return s


def _format_quotient_derivative(num_simp: sp.Expr, den: sp.Expr) -> str:
    den_sq = sp.Pow(den, 2, evaluate=False)
    return rf"\frac{{{_moeys_latex(num_simp)}}}{{{_moeys_latex(den_sq)}}}"


def solve_derivative(
    expr_latex: str,
    var_name: str,
    raw_latex: str,
    func_name: str = "f",
) -> dict[str, Any]:
    var = sp.Symbol(var_name)
    raw_expr = parse_latex(expr_latex).doit()
    expr = _normalize_sympy_expr(raw_expr, var)

    true_deriv = sp.simplify(sp.diff(expr, var))
    norm_latex = f"{func_name}({var_name}) = {_moeys_latex(expr)}"
    steps: list[dict[str, Any]] = []

    num, den = sp.fraction(expr)
    has_explicit_den = any(
        isinstance(f, sp.Pow) and f.exp.is_number and f.exp < 0 and f.base.has(var)
        for f in sp.Mul.make_args(expr)
    )
    is_quotient = has_explicit_den and den != 1 and den.has(var)

    # 1. Quotient Rule: (u / v)' = (u'v - uv') / v^2
    if is_quotient:
        method = "derivative_quotient"
        u = num
        v = den
        du = sp.simplify(sp.diff(u, var))
        dv = sp.simplify(sp.diff(v, var))
        raw_top = du * v - u * dv
        simp_top = sp.simplify(sp.expand(raw_top))
        final_latex = _format_quotient_derivative(simp_top, v)

        if sp.simplify(simp_top / (v**2) - true_deriv) != 0:
            raise ValueError("Derivative cross-check mismatch")

        steps.append(
            {
                "title_km": "អនុវត្តរូបមន្តដេរីវេនៃផលចែក (u/v)' = (u'v - uv') / v² ៖",
                "latex": (
                    rf"{func_name}'({var_name}) = "
                    rf"\frac{{({_moeys_latex(u)})'({_moeys_latex(v)}) - ({_moeys_latex(u)})({_moeys_latex(v)})'}}"
                    rf"{{({_moeys_latex(v)})^2}}"
                ),
                "explanation_km": (
                    f"តាង u = {_moeys_latex(u)} និង v = {_moeys_latex(v)} "
                    "រួចអនុវត្តរូបមន្តដេរីវេនៃផលចែក។"
                ),
                "sub_steps_latex": [
                    f"u' = ({_moeys_latex(u)})' = {_moeys_latex(du)}",
                    f"v' = ({_moeys_latex(v)})' = {_moeys_latex(dv)}",
                ],
                "rubric_tip_km": "ប្រយ័ត្នសញ្ញាដក (-) នៅចន្លោះ u'v និង uv' និងរក្សាភាគបែងជាទម្រង់ការេ v² ដោយមិនបាច់ពន្លាត។",
            }
        )
        steps.append(
            {
                "title_km": "គណនាដេរីវេ និងបង្រួមភាគយក៖",
                "latex": (
                    rf"{func_name}'({var_name}) = "
                    rf"\frac{{({_moeys_latex(du)})({_moeys_latex(v)}) - ({_moeys_latex(u)})({_moeys_latex(dv)})}}"
                    rf"{{({_moeys_latex(v)})^2}} = {final_latex}"
                ),
                "explanation_km": "ពន្លាត និងបង្រួមតួដូចគ្នានៅភាគយក រួចរក្សាភាគបែងជាការេ។",
                "sub_steps_latex": [],
            }
        )
        return {
            "problem_type": "derivative",
            "method": method,
            "input_latex": raw_latex,
            "normalized_latex": norm_latex,
            "opening_km": f"គណនាដេរីវេនៃអនុគមន៍ {norm_latex} ៖",
            "steps": steps,
            "conclusion_km": f"ដូច្នេះ ដេរីវេនៃអនុគមន៍ {func_name} គឺ៖",
            "final_answer_latex": f"{func_name}'({var_name}) = {final_latex}",
        }

    # 2. Product Rule: (u * v)' = u'v + uv'
    var_factors = [f for f in sp.Mul.make_args(expr) if f.has(var)]
    const_factors = [f for f in sp.Mul.make_args(expr) if not f.has(var)]
    if isinstance(expr, sp.Mul) and len(var_factors) >= 2:
        method = "derivative_product"
        c_mul = sp.Mul(*const_factors) if const_factors else sp.Integer(1)
        u = sp.simplify(c_mul * var_factors[0])
        v = sp.simplify(sp.Mul(*var_factors[1:]))
        du = sp.simplify(sp.diff(u, var))
        dv = sp.simplify(sp.diff(v, var))

        if sp.simplify(du * v + u * dv - true_deriv) != 0:
            raise ValueError("Product derivative cross-check mismatch")

        steps.append(
            {
                "title_km": "អនុវត្តរូបមន្តដេរីវេនៃផលគុណ (uv)' = u'v + uv' ៖",
                "latex": (
                    rf"{func_name}'({var_name}) = "
                    rf"({_moeys_latex(u)})'({_moeys_latex(v)}) + ({_moeys_latex(u)})({_moeys_latex(v)})'"
                ),
                "explanation_km": (
                    f"តាង u = {_moeys_latex(u)} និង v = {_moeys_latex(v)} "
                    "រួចអនុវត្តរូបមន្តដេរីវេនៃផលគុណ។"
                ),
                "sub_steps_latex": [
                    f"u' = {_moeys_latex(du)}",
                    f"v' = {_moeys_latex(dv)}",
                ],
                "rubric_tip_km": "ត្រូវគណនាដេរីវេម្តងមួយកត្តា (u'v + uv') មិនមែន u'·v' ទេ។",
            }
        )
        steps.append(
            {
                "title_km": "គណនាដេរីវេ និងបង្រួមកន្សោម៖",
                "latex": (
                    rf"{func_name}'({var_name}) = "
                    rf"({_moeys_latex(du)})({_moeys_latex(v)}) + ({_moeys_latex(u)})({_moeys_latex(dv)}) = {_moeys_latex(true_deriv)}"
                ),
                "explanation_km": "ជំនួស u', v' រួចពន្លាត និងបង្រួមតួដូចគ្នា (ឬដាក់ជាកត្តារួម)។",
                "sub_steps_latex": [],
            }
        )
        return {
            "problem_type": "derivative",
            "method": method,
            "input_latex": raw_latex,
            "normalized_latex": norm_latex,
            "opening_km": f"គណនាដេរីវេនៃអនុគមន៍ {norm_latex} ៖",
            "steps": steps,
            "conclusion_km": f"ដូច្នេះ ដេរីវេនៃអនុគមន៍ {func_name} គឺ៖",
            "final_answer_latex": f"{func_name}'({var_name}) = {_moeys_latex(true_deriv)}",
        }

    # 3. Chain Rule vs Polynomial / Power Sum
    has_composite = any(
        isinstance(node, (sp.exp, sp.log, sp.sin, sp.cos, sp.tan))
        or (isinstance(node, sp.Pow) and node.base != var and node.base.has(var))
        for node in sp.preorder_traversal(expr)
    )

    if has_composite:
        method = "derivative_chain"
        terms = sp.Add.make_args(expr)
        term_lines = [
            rf"\left({_moeys_latex(t)}\right)' = {_moeys_latex(sp.simplify(sp.diff(t, var)))}"
            for t in terms
        ]
        steps.append(
            {
                "title_km": "អនុវត្តរូបមន្តដេរីវេនៃអនុគមន៍បណ្តាក់ (Chain Rule)៖",
                "latex": rf"{func_name}'({var_name}) = {_moeys_latex(true_deriv)}",
                "explanation_km": (
                    "ប្រើរូបមន្តដេរីវេនៃអនុគមន៍បណ្តាក់៖ "
                    "(uⁿ)' = n·uⁿ⁻¹·u', (√u)' = u'/(2√u), (eᵘ)' = u'eᵘ, (ln u)' = u'/u, (sin u)' = u'cos u, (cos u)' = -u'sin u។"
                ),
                "sub_steps_latex": term_lines,
                "rubric_tip_km": "កុំភ្លេចគុណនឹង u' (ដេរីវេនៃកន្សោមខាងក្នុង) ជានិច្ច!",
            }
        )
    else:
        method = "derivative_power_sum"
        terms = sp.Add.make_args(expr)
        term_lines = [
            rf"\left({_moeys_latex(t)}\right)' = {_moeys_latex(sp.simplify(sp.diff(t, var)))}"
            for t in terms
        ]
        steps.append(
            {
                "title_km": "គណនាដេរីវេតាមតួនីមួយៗដោយប្រើរូបមន្ត (xⁿ)' = n·xⁿ⁻¹ និង (c)' = 0 ៖",
                "latex": rf"{func_name}'({var_name}) = {_moeys_latex(true_deriv)}",
                "explanation_km": "ដេរីវេនៃផលបូកស្មើនឹងផលបូកនៃដេរីវេ ហើយដេរីវេនៃចំនួនថេរស្មើនឹង 0។",
                "sub_steps_latex": term_lines,
                "rubric_tip_km": "ទម្លាក់ស្វ័យគុណ n ចុះមកគុណនឹងមេគុណ រួចបន្ថយស្វ័យគុណ 1 (n - 1)។",
            }
        )

    return {
        "problem_type": "derivative",
        "method": method,
        "input_latex": raw_latex,
        "normalized_latex": norm_latex,
        "opening_km": f"គណនាដេរីវេនៃអនុគមន៍ {norm_latex} ៖",
        "steps": steps,
        "conclusion_km": f"ដូច្នេះ ដេរីវេនៃអនុគមន៍ {func_name} គឺ៖",
        "final_answer_latex": f"{func_name}'({var_name}) = {_moeys_latex(true_deriv)}",
    }