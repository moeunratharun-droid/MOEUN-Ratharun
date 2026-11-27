from __future__ import annotations

import sympy as sp
from typing import Any


def _build_solution_set(
    op: str,
    a_positive: bool,
    roots: list[sp.Expr],
) -> str:
    want_positive = op in (">", r"\ge")
    include_zero = op in (r"\le", r"\ge")
    same_as_a = want_positive == a_positive

    if len(roots) == 0:
        return r"S = \mathbb{R}" if same_as_a else r"S = \varnothing"

    if len(roots) == 1:
        r0 = sp.latex(roots[0])
        if same_as_a:
            return r"S = \mathbb{R}" if include_zero else f"S = \\mathbb{{R}} \\setminus \\{{{r0}\\}}"
        return f"S = \\{{{r0}\\}}" if include_zero else r"S = \varnothing"

    r1, r2 = sp.latex(roots[0]), sp.latex(roots[1])
    if same_as_a:
        if include_zero:
            return f"S = (-\\infty, {r1}] \\cup [{r2}, +\\infty)"
        return f"S = (-\\infty, {r1}) \\cup ({r2}, +\\infty)"

    if include_zero:
        return f"S = [{r1}, {r2}]"
    return f"S = ({r1}, {r2})"


def solve_quadratic_inequality(
    lhs_expr: sp.Expr,
    rhs_expr: sp.Expr,
    operator: str,
    var: sp.Symbol,
    raw_latex: str,
) -> dict[str, Any]:
    steps: list[dict[str, Any]] = []
    poly_expr = sp.expand(lhs_expr - rhs_expr)
    poly = sp.Poly(poly_expr, var)

    if poly.degree() != 2:
        raise ValueError("Not a quadratic inequality")

    a, b, c = poly.all_coeffs()
    a_positive = bool(a > 0)
    sign_a = "+" if a_positive else "-"
    opp_a = "-" if a_positive else "+"

    if rhs_expr != 0:
        steps.append(
            {
                "title_km": "បោះតួទាំងអស់មកអង្គទី១",
                "latex": f"\\Leftrightarrow {sp.latex(poly_expr)} {operator} 0",
                "explanation_km": (
                    "បោះគ្រប់តួទៅអង្គទីមួយ ដើម្បីបានទម្រង់ស្តង់ដារ ax^2 + bx + c ធៀបនឹង 0។"
                ),
            }
        )

    steps.append(
        {
            "title_km": "តាងត្រីធាដឺក្រេទី២ និងដោះស្រាយសមីការ f(x) = 0",
            "latex": f"\\text{{តាង }} f({sp.latex(var)}) = {sp.latex(poly_expr)} = 0",
            "explanation_km": "ដើម្បីសិក្សាសញ្ញានៃត្រីធាដឺក្រេទី២ ជាដំបូងត្រូវរកឫសនៃសមីការ f(x) = 0។",
        }
    )

    use_delta_prime = bool(b.is_Integer and int(b) % 2 == 0)
    roots: list[sp.Expr] = []

    if use_delta_prime:
        method_name = "sign_table_delta_prime"
        b_prime = b / 2
        dp = sp.simplify(b_prime**2 - a * c)
        steps.append(
            {
                "title_km": "គណនាឌីស្គ្រីមីណង់រួម Δ'",
                "latex": (
                    f"a = {sp.latex(a)}, \\; b' = {sp.latex(b_prime)}, \\; c = {sp.latex(c)} \\\\"
                    f"\\Delta' = b'^2 - ac = ({sp.latex(b_prime)})^2 - ({sp.latex(a)})({sp.latex(c)}) = {sp.latex(dp)}"
                ),
                "explanation_km": "ដោយ b ជាចំនួនគូ យើងប្រើ Δ' = b'^2 - ac ដើម្បីរកឫសនៃត្រីធា។",
            }
        )
        if dp > 0:
            sqrt_dp = sp.sqrt(dp)
            r1 = sp.simplify((-b_prime - sqrt_dp) / a)
            r2 = sp.simplify((-b_prime + sqrt_dp) / a)
            roots = sorted([r1, r2], key=lambda v: float(v.evalf()))
            steps.append(
                {
                    "title_km": "រកឫសទាំងពីរនៃត្រីធា",
                    "latex": (
                        f"\\Delta' > 0 \\Rightarrow \\sqrt{{\\Delta'}} = {sp.latex(sqrt_dp)} \\\\"
                        f"{sp.latex(var)}_1 = {sp.latex(roots[0])}, \\; {sp.latex(var)}_2 = {sp.latex(roots[1])}"
                    ),
                    "explanation_km": "ត្រីធាមានឫសពីរផ្សេងគ្នា x_1 < x_2 ប្រើសម្រាប់បែងចែកចន្លោះក្នុងតារាងសញ្ញា។",
                }
            )
        elif dp == 0:
            r0 = sp.simplify(-b_prime / a)
            roots = [r0]
            steps.append(
                {
                    "title_km": "រកឫសឌុបនៃត្រីធា",
                    "latex": f"\\Delta' = 0 \\Rightarrow {sp.latex(var)}_0 = -\\frac{{b'}}{{a}} = {sp.latex(r0)}",
                    "explanation_km": "ពេល Δ' = 0 ត្រីធាមានសញ្ញាដូច a ជានិច្ច លើកលែងតែត្រង់ឫសឌុប x_0 ដែល f(x_0) = 0។",
                }
            )
        else:
            steps.append(
                {
                    "title_km": "ត្រីធាគ្មានឫសពិត",
                    "latex": r"\Delta' < 0 \Rightarrow f(x) \text{ មានសញ្ញាដូច } a \text{ ជានិច្ច } (\forall x \in \mathbb{R})",
                    "explanation_km": "ពេល Δ' < 0 ត្រីធាគ្មានឫសពិតទេ ហើយមានសញ្ញាដូចមេគុណ a លើគ្រប់ R។",
                }
            )
    else:
        method_name = "sign_table_delta"
        delta = sp.simplify(b**2 - 4 * a * c)
        steps.append(
            {
                "title_km": "គណនាឌីស្គ្រីមីណង់ Δ",
                "latex": (
                    f"a = {sp.latex(a)}, \\; b = {sp.latex(b)}, \\; c = {sp.latex(c)} \\\\"
                    f"\\Delta = b^2 - 4ac = ({sp.latex(b)})^2 - 4({sp.latex(a)})({sp.latex(c)}) = {sp.latex(delta)}"
                ),
                "explanation_km": "គណនា Δ = b^2 - 4ac ដើម្បីរកឫស និងកំណត់សញ្ញានៃត្រីធា។",
            }
        )
        if delta > 0:
            sqrt_d = sp.sqrt(delta)
            r1 = sp.simplify((-b - sqrt_d) / (2 * a))
            r2 = sp.simplify((-b + sqrt_d) / (2 * a))
            roots = sorted([r1, r2], key=lambda v: float(v.evalf()))
            steps.append(
                {
                    "title_km": "រកឫសទាំងពីរនៃត្រីធា",
                    "latex": (
                        f"\\Delta > 0 \\Rightarrow \\sqrt{{\\Delta}} = {sp.latex(sqrt_d)} \\\\"
                        f"{sp.latex(var)}_1 = {sp.latex(roots[0])}, \\; {sp.latex(var)}_2 = {sp.latex(roots[1])}"
                    ),
                    "explanation_km": "ត្រីធាមានឫសពីរផ្សេងគ្នា x_1 < x_2 ប្រើសម្រាប់បែងចែកចន្លោះក្នុងតារាងសញ្ញា។",
                }
            )
        elif delta == 0:
            r0 = sp.simplify(-b / (2 * a))
            roots = [r0]
            steps.append(
                {
                    "title_km": "រកឫសឌុបនៃត្រីធា",
                    "latex": f"\\Delta = 0 \\Rightarrow {sp.latex(var)}_0 = -\\frac{{b}}{{2a}} = {sp.latex(r0)}",
                    "explanation_km": "ពេល Δ = 0 ត្រីធាមានសញ្ញាដូច a ជានិច្ច លើកលែងតែត្រង់ឫសឌុប x_0។",
                }
            )
        else:
            steps.append(
                {
                    "title_km": "ត្រីធាគ្មានឫសពិត",
                    "latex": r"\Delta < 0 \Rightarrow f(x) \text{ មានសញ្ញាដូច } a \text{ ជានិច្ច } (\forall x \in \mathbb{R})",
                    "explanation_km": "ពេល Δ < 0 ត្រីធាគ្មានឫសពិតទេ ហើយមានសញ្ញាដូចមេគុណ a លើគ្រប់ R។",
                }
            )

    if len(roots) == 2:
        x_points = [r"-\infty", sp.latex(roots[0]), sp.latex(roots[1]), r"+\infty"]
        intervals = [sign_a, opp_a, sign_a]
        root_markers = ["0", "0"]
        table_rule_km = (
            "ក្នុងចន្លោះឫស (x_1, x_2) ត្រីធាមានសញ្ញាផ្ទុយពី a "
            "និងក្រៅចន្លោះឫសមានសញ្ញាដូច a។"
        )
    elif len(roots) == 1:
        x_points = [r"-\infty", sp.latex(roots[0]), r"+\infty"]
        intervals = [sign_a, sign_a]
        root_markers = ["0"]
        table_rule_km = "ត្រីធាមានសញ្ញាដូច a ជានិច្ច និងស្មើ 0 ត្រង់ឫសឌុប x_0។"
    else:
        x_points = [r"-\infty", r"+\infty"]
        intervals = [sign_a]
        root_markers = []
        table_rule_km = "ត្រីធាគ្មានឫសពិត ដូច្នេះមានសញ្ញាដូច a លើគ្រប់ចំនួនពិត។"

    sign_table = {
        "variable": sp.latex(var),
        "expression_latex": f"f({sp.latex(var)})",
        "x_points": x_points,
        "intervals": intervals,
        "root_markers": root_markers,
        "a_sign": sign_a,
    }

    steps.append(
        {
            "title_km": "សង់តារាងសញ្ញានៃ f(x)",
            "latex": f"a = {sp.latex(a)} {'> 0' if a_positive else '< 0'}",
            "explanation_km": table_rule_km,
            "has_sign_table": True,
        }
    )

    final_answer_latex = _build_solution_set(operator, a_positive, roots)
    steps.append(
        {
            "title_km": "ទាញរកសំណុំចម្លើយពីតារាងសញ្ញា",
            "latex": f"\\text{{តាមតារាងសញ្ញា }} f({sp.latex(var)}) {operator} 0 \\Rightarrow {final_answer_latex}",
            "explanation_km": (
                "ជ្រើសរើសចន្លោះដែលមានសញ្ញាត្រូវតាមវិសមីការ។ "
                "ប្រើវង់ក្រចកកោង ( ) សម្រាប់ < ឬ > និងវង់ក្រចកជ្រុង [ ] សម្រាប់ ≤ ឬ ≥។"
            ),
        }
    )

    return {
        "problem_type": "quadratic_inequality",
        "method": method_name,
        "input_latex": raw_latex,
        "steps": steps,
        "final_answer_latex": final_answer_latex,
        "sign_table": sign_table,
    }