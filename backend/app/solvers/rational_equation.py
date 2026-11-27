from __future__ import annotations

import sympy as sp
from typing import Any


def _extract_var_denominators(expr: sp.Expr, var: sp.Symbol) -> list[sp.Expr]:
    denoms: list[sp.Expr] = []
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.Pow) and node.exp.is_number and node.exp < 0:
            base = sp.expand(node.base)
            if base.has(var) and not any(sp.simplify(base - d) == 0 for d in denoms):
                denoms.append(base)
    return denoms


def _extract_all_denominators(lhs: sp.Expr, rhs: sp.Expr) -> list[sp.Expr]:
    denoms: list[sp.Expr] = []
    for side in (lhs, rhs):
        for term in sp.Add.make_args(side):
            _, d = sp.fraction(sp.together(term))
            d_exp = sp.expand(d)
            if d_exp != 1 and not any(sp.simplify(d_exp - existing) == 0 for existing in denoms):
                denoms.append(d_exp)
    return denoms


def _lcm_expressions(exprs: list[sp.Expr], var: sp.Symbol) -> sp.Expr:
    if not exprs:
        return sp.Integer(1)
    lcd = exprs[0]
    for e in exprs[1:]:
        lcd = sp.lcm(lcd, e)
    return sp.factor(lcd)


def _format_set_latex(values: list[sp.Expr]) -> str:
    return r"\{ " + ", \\; ".join(sp.latex(v) for v in values) + r" \}"


def _solve_reduced_polynomial(
    poly_expr: sp.Expr,
    var: sp.Symbol,
    steps: list[dict[str, Any]],
) -> tuple[str, list[sp.Expr], bool]:
    """Returns (method_name, real_roots_sorted, is_identity)."""
    poly = sp.Poly(poly_expr, var)
    deg = poly.degree()

    if deg <= 0:
        if sp.simplify(poly_expr) == 0:
            steps.append(
                {
                    "title_km": "សមីការពិតជានិច្ច",
                    "latex": r"0x = 0 \quad (\text{ពិតជានិច្ច})",
                    "explanation_km": (
                        "គ្រប់តម្លៃនៃអថេរដែលបំពេញលក្ខខណ្ឌកំណត់ សុទ្ធតែជាឫសនៃសមីការ។"
                    ),
                }
            )
            return "rational_identity", [], True
        steps.append(
            {
                "title_km": "សមីការគ្មានឫស",
                "latex": f"{sp.latex(poly_expr)} = 0 \\quad (\\text{{មិនពិត}})",
                "explanation_km": "អង្គទាំងសងខាងមិនស្មើគ្នាទេ ដូច្នេះសមីការគ្មានឫសឡើយ។",
            }
        )
        return "rational_contradiction", [], False

    if deg == 1:
        a, b = poly.all_coeffs()
        root = sp.simplify(-b / a)
        steps.append(
            {
                "title_km": "ដោះស្រាយសមីការដឺក្រេទី១",
                "latex": f"\\Leftrightarrow {sp.latex(a * var)} = {sp.latex(-b)} \\Leftrightarrow {sp.latex(var)} = {sp.latex(root)}",
                "explanation_km": (
                    "បោះតួថេរទៅអង្គទីពីរដោយប្តូរសញ្ញា រួចចែកអង្គទាំងសងខាងនឹងមេគុណរបស់ x។"
                ),
            }
        )
        return "rational_linear", [root], False

    if deg == 2:
        a, b, c = poly.all_coeffs()
        if a.is_number and a < 0:
            a, b, c = -a, -b, -c
            poly_expr = sp.expand(-poly_expr)
            steps.append(
                {
                    "title_km": "សម្រួលសញ្ញាមេគុណ a",
                    "latex": f"\\Leftrightarrow {sp.latex(poly_expr)} = 0",
                    "explanation_km": "គុណអង្គទាំងសងខាងនឹង -1 ដើម្បីឱ្យមេគុណ a > 0 ងាយស្រួលគណនា។",
                }
            )

        use_delta_prime = bool(b.is_Integer and int(b) % 2 == 0)
        if use_delta_prime:
            b_prime = b / 2
            dp = sp.simplify(b_prime**2 - a * c)
            steps.append(
                {
                    "title_km": "គណនាឌីស្គ្រីមីណង់រួម Δ'",
                    "latex": (
                        f"a = {sp.latex(a)}, \\; b' = {sp.latex(b_prime)}, \\; c = {sp.latex(c)} \\\\"
                        f"\\Delta' = b'^2 - ac = ({sp.latex(b_prime)})^2 - ({sp.latex(a)})({sp.latex(c)}) = {sp.latex(dp)}"
                    ),
                    "explanation_km": (
                        "ដោយ b ជាចំនួនគូ យើងប្រើរូបមន្ត Δ' = b'^2 - ac ដែល b' = b/2 តាមស្តង់ដារក្រសួងអប់រំ។"
                    ),
                }
            )
            if dp < 0:
                steps.append(
                    {
                        "title_km": "ពិនិត្យសញ្ញា Δ'",
                        "latex": r"\Delta' < 0 \Rightarrow \text{សមីការគ្មានឫសពិត}",
                        "explanation_km": "ពេល Δ' < 0 សមីការដឺក្រេទី២គ្មានឫសក្នុងសំណុំចំនួនពិត R ទេ។",
                    }
                )
                return "rational_quadratic_delta_prime", [], False
            if dp == 0:
                r0 = sp.simplify(-b_prime / a)
                steps.append(
                    {
                        "title_km": "រកឫសឌុប",
                        "latex": f"\\Delta' = 0 \\Rightarrow {sp.latex(var)}_1 = {sp.latex(var)}_2 = -\\frac{{b'}}{{a}} = {sp.latex(r0)}",
                        "explanation_km": "ពេល Δ' = 0 សមីការមានឫសឌុបតែមួយគឺ x = -b'/a។",
                    }
                )
                return "rational_quadratic_delta_prime", [r0], False

            sqrt_dp = sp.sqrt(dp)
            r1 = sp.simplify((-b_prime - sqrt_dp) / a)
            r2 = sp.simplify((-b_prime + sqrt_dp) / a)
            roots = sorted([r1, r2], key=lambda v: float(v.evalf()))
            steps.append(
                {
                    "title_km": "រកឫសទាំងពីរតាម Δ'",
                    "latex": (
                        f"\\Delta' > 0 \\Rightarrow \\sqrt{{\\Delta'}} = {sp.latex(sqrt_dp)} \\\\"
                        f"{sp.latex(var)}_1 = {sp.latex(roots[0])}, \\; {sp.latex(var)}_2 = {sp.latex(roots[1])}"
                    ),
                    "explanation_km": "ពេល Δ' > 0 សមីការមានឫសពីរផ្សេងគ្នាគឺ x = (-b' ± √Δ') / a។",
                }
            )
            return "rational_quadratic_delta_prime", roots, False

        delta = sp.simplify(b**2 - 4 * a * c)
        steps.append(
            {
                "title_km": "គណនាឌីស្គ្រីមីណង់ Δ",
                "latex": (
                    f"a = {sp.latex(a)}, \\; b = {sp.latex(b)}, \\; c = {sp.latex(c)} \\\\"
                    f"\\Delta = b^2 - 4ac = ({sp.latex(b)})^2 - 4({sp.latex(a)})({sp.latex(c)}) = {sp.latex(delta)}"
                ),
                "explanation_km": "ប្រើរូបមន្តឌីស្គ្រីមីណង់ Δ = b^2 - 4ac ដើម្បីកំណត់ចំនួនឫសនៃសមីការ។",
            }
        )
        if delta < 0:
            steps.append(
                {
                    "title_km": "ពិនិត្យសញ្ញា Δ",
                    "latex": r"\Delta < 0 \Rightarrow \text{សមីការគ្មានឫសពិត}",
                    "explanation_km": "ពេល Δ < 0 សមីការដឺក្រេទី២គ្មានឫសក្នុងសំណុំចំនួនពិត R ទេ។",
                }
            )
            return "rational_quadratic_delta", [], False
        if delta == 0:
            r0 = sp.simplify(-b / (2 * a))
            steps.append(
                {
                    "title_km": "រកឫសឌុប",
                    "latex": f"\\Delta = 0 \\Rightarrow {sp.latex(var)}_1 = {sp.latex(var)}_2 = -\\frac{{b}}{{2a}} = {sp.latex(r0)}",
                    "explanation_km": "ពេល Δ = 0 សមីការមានឫសឌុបតែមួយគឺ x = -b/(2a)។",
                }
            )
            return "rational_quadratic_delta", [r0], False

        sqrt_d = sp.sqrt(delta)
        r1 = sp.simplify((-b - sqrt_d) / (2 * a))
        r2 = sp.simplify((-b + sqrt_d) / (2 * a))
        roots = sorted([r1, r2], key=lambda v: float(v.evalf()))
        steps.append(
            {
                "title_km": "រកឫសទាំងពីរតាម Δ",
                "latex": (
                    f"\\Delta > 0 \\Rightarrow \\sqrt{{\\Delta}} = {sp.latex(sqrt_d)} \\\\"
                    f"{sp.latex(var)}_1 = {sp.latex(roots[0])}, \\; {sp.latex(var)}_2 = {sp.latex(roots[1])}"
                ),
                "explanation_km": "ពេល Δ > 0 សមីការមានឫសពីរផ្សេងគ្នាគឺ x = (-b ± √Δ) / (2a)។",
            }
        )
        return "rational_quadratic_delta", roots, False

    factored = sp.factor(poly_expr)
    sol_set = sp.solveset(poly_expr, var, domain=sp.S.Reals)
    if not isinstance(sol_set, sp.FiniteSet):
        raise ValueError("Unsupported higher-degree rational equation")
    roots = sorted(list(sol_set), key=lambda v: float(v.evalf()))
    steps.append(
        {
            "title_km": "ដាក់ជាផលគុណកត្តា និងរកឫស",
            "latex": f"\\Leftrightarrow {sp.latex(factored)} = 0",
            "explanation_km": "ដាក់ពហុធាជាផលគុណកត្តា រួចឱ្យកត្តានីមួយៗស្មើសូន្យ។",
        }
    )
    return "rational_factor", roots, False


def solve_rational_equation(
    lhs_expr: sp.Expr,
    rhs_expr: sp.Expr,
    var: sp.Symbol,
    raw_latex: str,
) -> dict[str, Any]:
    steps: list[dict[str, Any]] = []

    var_denoms = _extract_var_denominators(lhs_expr, var)
    for d in _extract_var_denominators(rhs_expr, var):
        if not any(sp.simplify(d - existing) == 0 for existing in var_denoms):
            var_denoms.append(d)

    if not var_denoms:
        raise ValueError("Not a rational equation")

    excluded_set: list[sp.Expr] = []
    domain_clauses: list[str] = []
    for d in var_denoms:
        domain_clauses.append(f"{sp.latex(d)} \\neq 0")
        sol = sp.solveset(d, var, domain=sp.S.Reals)
        if isinstance(sol, sp.FiniteSet):
            for val in sol:
                if not any(sp.simplify(val - ex) == 0 for ex in excluded_set):
                    excluded_set.append(sp.simplify(val))

    excluded_set.sort(key=lambda v: float(v.evalf()))

    if excluded_set:
        excl_latex = ", \\; ".join(f"{sp.latex(var)} \\neq {sp.latex(v)}" for v in excluded_set)
        domain_latex = (
            r"\text{លក្ខខណ្ឌកំណត់៖ } "
            + ", \\; ".join(domain_clauses)
            + r" \Leftrightarrow "
            + excl_latex
        )
    else:
        domain_latex = (
            r"\text{លក្ខខណ្ឌកំណត់៖ } "
            + ", \\; ".join(domain_clauses)
            + r" \quad (\forall "
            + sp.latex(var)
            + r" \in \mathbb{R})"
        )

    steps.append(
        {
            "title_km": "លក្ខខណ្ឌកំណត់នៃសមីការ",
            "latex": domain_latex,
            "explanation_km": (
                "សមីការសនិទានមានន័យលុះត្រាតែគ្រប់ភាគបែងខុសពីសូន្យ។ "
                "ត្រូវរកលក្ខខណ្ឌកំណត់ជានិច្ចមុននឹងបំបាត់ភាគបែង ដើម្បីផ្ទៀងផ្ទាត់ឫសចុងក្រោយ។"
            ),
        }
    )

    all_denoms = _extract_all_denominators(lhs_expr, rhs_expr)
    lcd = _lcm_expressions(all_denoms, var)

    cleared_lhs = sp.expand(sp.cancel(lhs_expr * lcd))
    cleared_rhs = sp.expand(sp.cancel(rhs_expr * lcd))

    steps.append(
        {
            "title_km": "តម្រូវភាគបែងរួម និងបំបាត់ភាគបែង",
            "latex": (
                f"\\text{{ភាគបែងរួម៖ }} {sp.latex(lcd)} \\\\"
                f"\\text{{សមីការទៅជា៖ }} {sp.latex(cleared_lhs)} = {sp.latex(cleared_rhs)}"
            ),
            "explanation_km": (
                "គុណអង្គទាំងសងខាងនៃសមីការនឹងភាគបែងរួម ដើម្បីបំបាត់ភាគបែង និងទទួលបានសមីការពហុធា។"
            ),
        }
    )

    poly_expr = sp.expand(cleared_lhs - cleared_rhs)
    if cleared_rhs != 0:
        steps.append(
            {
                "title_km": "បោះតួទាំងអស់មកអង្គទី១",
                "latex": f"\\Leftrightarrow {sp.latex(poly_expr)} = 0",
                "explanation_km": "បោះគ្រប់តួពីអង្គទីពីរមកអង្គទីមួយ រួចផ្តុំតួដូចគ្នាឱ្យអង្គទីពីរស្មើសូន្យ។",
            }
        )

    method_name, candidate_roots, is_identity = _solve_reduced_polynomial(poly_expr, var, steps)

    if is_identity:
        if excluded_set:
            final_latex = f"{sp.latex(var)} \\in \\mathbb{{R}} \\setminus {_format_set_latex(excluded_set)}"
        else:
            final_latex = f"{sp.latex(var)} \\in \\mathbb{{R}}"
        return {
            "problem_type": "rational_equation",
            "method": method_name,
            "input_latex": raw_latex,
            "steps": steps,
            "final_answer_latex": final_latex,
            "excluded_values_latex": [sp.latex(v) for v in excluded_set],
            "sign_table": None,
        }

    accepted: list[sp.Expr] = []
    check_lines: list[str] = []
    root_verdicts: list[dict[str, str]] = []

    for idx, r in enumerate(candidate_roots, start=1):
        is_excluded = any(sp.simplify(r - ex) == 0 for ex in excluded_set)
        verdict = "មិនយក" if is_excluded else "យក"
        var_label = f"{sp.latex(var)}_{idx}" if len(candidate_roots) > 1 else sp.latex(var)
        check_lines.append(f"{var_label} = {sp.latex(r)} \\quad (\\text{{{verdict}}})")
        root_verdicts.append({"root_latex": sp.latex(r), "verdict": verdict})
        if not is_excluded:
            accepted.append(r)

    if candidate_roots:
        steps.append(
            {
                "title_km": "ផ្ទៀងផ្ទាត់ជាមួយលក្ខខណ្ឌកំណត់",
                "latex": r" \\ ".join(check_lines),
                "explanation_km": (
                    "ប្រៀបធៀបឫសដែលរកឃើញជាមួយលក្ខខណ្ឌកំណត់៖ "
                    "ឫសណាដែលធ្វើឱ្យភាគបែងស្មើសូន្យត្រូវ «មិនយក» ចំណែកឫសដែលបំពេញលក្ខខណ្ឌត្រូវ «យក»។"
                ),
            }
        )

    if not accepted:
        final_latex = r"S = \varnothing"
    elif len(accepted) == 1:
        final_latex = f"{sp.latex(var)} = {sp.latex(accepted[0])}"
    else:
        final_latex = ", \\; ".join(
            f"{sp.latex(var)}_{i} = {sp.latex(r)}" for i, r in enumerate(accepted, start=1)
        )

    return {
        "problem_type": "rational_equation",
        "method": method_name,
        "input_latex": raw_latex,
        "steps": steps,
        "final_answer_latex": final_latex,
        "excluded_values_latex": [sp.latex(v) for v in excluded_set],
        "root_verdicts": root_verdicts,
        "sign_table": None,
    }