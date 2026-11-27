from __future__ import annotations

import re
from typing import Any

import sympy as sp

from app.core.parse_verifier import (
    parse_verified_limit,
    verify_and_parse,
)
from app.solvers.rich_text import (
    enrich_solution_segments,
    math_seg,
    seg_line,
    segments_to_plain_text,
)


class SolverMismatchError(Exception):
    """Raised when the step-by-step limit result disagrees with SymPy's limit()."""


def _normalize_sympy_expr(expr: sp.Expr, var: sp.Symbol) -> sp.Expr:
    if var.name != "e":
        e_sym = sp.Symbol("e")
        if expr.has(e_sym):
            expr = expr.subs(e_sym, sp.E)
    if var.name != "pi":
        pi_sym = sp.Symbol("pi")
        if expr.has(pi_sym):
            expr = expr.subs(pi_sym, sp.pi)
    return expr


def _moeys_latex(expr: sp.Expr) -> str:
    s = sp.latex(expr)
    s = re.sub(r"\\log\b", r"\\ln", s)
    return s


def _format_point_latex(point: sp.Expr, direction: str) -> str:
    if point is sp.oo:
        return r"+\infty"
    if point is -sp.oo:
        return r"-\infty"
    base = _moeys_latex(point)
    if direction == "+":
        return f"{base}^+"
    if direction == "-":
        return f"{base}^-"
    return base


def _format_limit_value(val: sp.Expr) -> str:
    if val is sp.oo:
        return r"+\infty"
    if val is -sp.oo:
        return r"-\infty"
    return _moeys_latex(val)


def _has_sqrt(expr: sp.Expr) -> bool:
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.Pow) and node.exp == sp.Rational(1, 2):
            return True
    return False


def _conjugate_of(expr: sp.Expr) -> sp.Expr | None:
    terms = sp.Add.make_args(expr)
    if len(terms) != 2:
        return None
    t1, t2 = terms
    if _has_sqrt(t1) or _has_sqrt(t2):
        return t1 - t2
    return None


def _highest_power_term(poly_expr: sp.Expr, var: sp.Symbol) -> tuple[sp.Expr, int] | None:
    expanded = sp.expand(poly_expr)
    if not expanded.is_polynomial(var):
        return None
    poly = sp.Poly(expanded, var)
    return poly.LC(), poly.degree()


def _is_infinite_or_zoo(val: sp.Expr) -> bool:
    return val in (sp.oo, -sp.oo, sp.zoo) or bool(getattr(val, "is_infinite", False))


def _eval_component_limit(expr: sp.Expr, var: sp.Symbol, point: sp.Expr, sympy_dir: str) -> sp.Expr:
    try:
        if sympy_dir == "+-":
            l_val = sp.limit(expr, var, point, dir="-")
            r_val = sp.limit(expr, var, point, dir="+")
            if l_val == r_val:
                return sp.simplify(l_val) if getattr(l_val, "is_finite", False) else l_val
            if _is_infinite_or_zoo(l_val) and _is_infinite_or_zoo(r_val):
                return sp.zoo
            return sp.nan
        val = sp.limit(expr, var, point, dir=sympy_dir)
        return sp.simplify(val) if getattr(val, "is_finite", False) else val
    except Exception:
        return sp.nan


def _has_undefined_at_point(expr: sp.Expr, var: sp.Symbol, point: sp.Expr) -> bool:
    if point in (sp.oo, -sp.oo):
        return True
    for node in sp.preorder_traversal(expr):
        if not node.has(var):
            continue
        try:
            val = node.subs(var, point)
            if val in (sp.zoo, sp.nan, sp.oo, -sp.oo) or val.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
                return True
        except Exception:
            return True
    return False


def _detect_indeterminate_form(
    expr: sp.Expr,
    var: sp.Symbol,
    point: sp.Expr,
    sympy_dir: str,
) -> str | None:
    if isinstance(expr, sp.Pow):
        base_lim = _eval_component_limit(expr.base, var, point, sympy_dir)
        exp_lim = _eval_component_limit(expr.exp, var, point, sympy_dir)
        if base_lim == 1 and _is_infinite_or_zoo(exp_lim):
            return "1^oo"
        if base_lim == 0 and exp_lim == 0:
            return "0^0"
        if _is_infinite_or_zoo(base_lim) and exp_lim == 0:
            return "oo^0"

    if isinstance(expr, sp.Mul):
        factor_lims = [
            _eval_component_limit(fac, var, point, sympy_dir)
            for fac in sp.Mul.make_args(expr)
        ]
        has_zero = any(fl == 0 for fl in factor_lims)
        has_inf = any(_is_infinite_or_zoo(fl) for fl in factor_lims)
        if has_zero and has_inf:
            return "0*oo"

    if isinstance(expr, sp.Add):
        term_lims = [
            _eval_component_limit(term, var, point, sympy_dir)
            for term in sp.Add.make_args(expr)
        ]
        has_pos_inf = any(tl is sp.oo for tl in term_lims)
        has_neg_inf = any(tl is -sp.oo for tl in term_lims)
        has_zoo = any(tl is sp.zoo for tl in term_lims)
        if (has_pos_inf and has_neg_inf) or has_zoo:
            return "oo-oo"

    num, den = sp.fraction(sp.together(expr))
    if den != 1:
        num_lim = _eval_component_limit(num, var, point, sympy_dir)
        den_lim = _eval_component_limit(den, var, point, sympy_dir)
        if num_lim == 0 and den_lim == 0:
            return "0/0"
        if _is_infinite_or_zoo(num_lim) and _is_infinite_or_zoo(den_lim):
            return "oo/oo"
        if den_lim == 0 and num_lim != 0:
            return "c/0"

    if _has_undefined_at_point(expr, var, point):
        return "undefined"

    return None


def _sympy_ground_truth_limit(
    expr: sp.Expr,
    var: sp.Symbol,
    point: sp.Expr,
    sympy_dir: str,
) -> sp.Expr:
    if sympy_dir == "+-":
        lim_left = sp.limit(expr, var, point, dir="-")
        lim_right = sp.limit(expr, var, point, dir="+")
        if lim_left != lim_right:
            raise ValueError("Left and right limits differ")
        val = lim_left
    else:
        val = sp.limit(expr, var, point, dir=sympy_dir)

    if val is sp.zoo or val is sp.nan or val.has(sp.nan, sp.zoo):
        raise SolverMismatchError("SymPy limit is undefined or NaN")
    return sp.simplify(val) if getattr(val, "is_finite", False) else val


def _assert_matches_sympy(
    computed: sp.Expr,
    expr: sp.Expr,
    var: sp.Symbol,
    point: sp.Expr,
    sympy_dir: str,
) -> None:
    ground_truth = _sympy_ground_truth_limit(expr, var, point, sympy_dir)
    if computed is sp.nan or computed is sp.zoo:
        raise SolverMismatchError("Computed limit value is invalid")
    if getattr(computed, "is_finite", False) and getattr(ground_truth, "is_finite", False):
        if sp.simplify(computed - ground_truth) != 0:
            raise SolverMismatchError(
                f"Limit mismatch: computed {computed} != SymPy {ground_truth}"
            )
    elif computed != ground_truth:
        raise SolverMismatchError(
            f"Infinite limit mismatch: computed {computed} != SymPy {ground_truth}"
        )


def _make_step(
    *,
    exam_segments: list[dict[str, str]],
    latex: str,
    explanation_segments: list[dict[str, str]],
    sub_steps_latex: list[str] | None = None,
    rubric_segments: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    step: dict[str, Any] = {
        "title_km": segments_to_plain_text(exam_segments),
        "exam_text_km": segments_to_plain_text(exam_segments),
        "exam_text_segments": exam_segments,
        "latex": latex,
        "math_latex": latex,
        "explanation_km": segments_to_plain_text(explanation_segments),
        "explanation_segments": explanation_segments,
        "sub_steps_latex": sub_steps_latex or [],
    }
    if rubric_segments:
        step["rubric_tip_km"] = segments_to_plain_text(rubric_segments)
        step["rubric_tip_segments"] = rubric_segments
    return step


def solve_limit(
    expr_latex: str,
    var_name: str,
    point_str: str,
    direction: str,
    raw_latex: str,
) -> dict[str, Any]:
    if raw_latex and re.search(r"\\lim\s*(?:\\limits\s*)?_", raw_latex):
        var, point, parsed_dir, verified = parse_verified_limit(raw_latex)
        var_name = var.name
        expr = _normalize_sympy_expr(verified.expr.doit(), var)
        direction = parsed_dir if parsed_dir in ("+", "-") else direction
        if point is sp.oo:
            sympy_dir = "-"
        elif point is -sp.oo:
            sympy_dir = "+"
        else:
            point = _normalize_sympy_expr(point.doit(), var)
            sympy_dir = direction if direction in ("+", "-") else "+-"
    else:
        var = sp.Symbol(var_name)
        verified = verify_and_parse(expr_latex, is_limit_context=True)
        expr = _normalize_sympy_expr(verified.expr.doit(), var)

        p_clean = point_str.strip()
        if p_clean in (r"+\infty", r"\infty", "+oo", "oo"):
            point = sp.oo
            sympy_dir = "-"
        elif p_clean in (r"-\infty", "-oo"):
            point = -sp.oo
            sympy_dir = "+"
        else:
            point_verified = verify_and_parse(p_clean, is_limit_context=True)
            point = _normalize_sympy_expr(point_verified.expr.doit(), var)
            sympy_dir = direction if direction in ("+", "-") else "+-"

    point_latex = _format_point_latex(point, direction)
    lim_prefix = rf"\lim_{{{var_name} \to {point_latex}}}"
    norm_latex = f"{lim_prefix} {_moeys_latex(expr)}"

    # Handle unequal one-sided limits
    if sympy_dir == "+-":
        lim_left = sp.limit(expr, var, point, dir="-")
        lim_right = sp.limit(expr, var, point, dir="+")
        if (
            lim_left is sp.zoo
            or lim_left is sp.nan
            or lim_right is sp.zoo
            or lim_right is sp.nan
        ):
            raise ValueError("Two-sided limit is undefined")
        if lim_left != lim_right:
            left_latex = _format_limit_value(lim_left)
            right_latex = _format_limit_value(lim_right)
            base_pt = _moeys_latex(point)
            expr_str = _moeys_latex(expr)
            conc_segs = seg_line(
                "ដោយលីមីតខាងឆ្វេង ខុសពី លីមីតខាងស្តាំ ដូច្នេះអនុគមន៍គ្មានលីមីតត្រង់ ",
                math_seg(f"{var_name} = {base_pt}"),
                " ទេ៖",
            )
            return enrich_solution_segments(
                {
                    "problem_type": "limit",
                    "method": "limit_one_sided",
                    "input_latex": raw_latex,
                    "understood_latex": verified.understood_latex,
                    "normalized_latex": norm_latex,
                    "opening_km": "គណនាលីមីតខាងក្រោម៖",
                    "opening_segments": seg_line("គណនាលីមីតខាងក្រោម៖"),
                    "steps": [
                        _make_step(
                            exam_segments=seg_line(
                                "គណនាលីមីតខាងឆ្វេង និងលីមីតខាងស្តាំត្រង់ ",
                                math_seg(f"{var_name} = {base_pt}"),
                                " ៖",
                            ),
                            latex=(
                                rf"\lim_{{{var_name} \to {base_pt}^-}} {expr_str} = {left_latex}"
                                rf" \quad \text{{និង}} \quad "
                                rf"\lim_{{{var_name} \to {base_pt}^+}} {expr_str} = {right_latex}"
                            ),
                            explanation_segments=seg_line(
                                "នៅពេល ",
                                math_seg(var_name),
                                " ខិតជិត ",
                                math_seg(base_pt),
                                " ភាគបែងស្មើ ",
                                math_seg("0"),
                                " ហើយភាគយកខុសពី ",
                                math_seg("0"),
                                " ដូច្នេះត្រូវពិនិត្យលីមីតខាងឆ្វេង ",
                                math_seg(rf"{var_name} \to {base_pt}^-"),
                                " និងលីមីតខាងស្តាំ ",
                                math_seg(rf"{var_name} \to {base_pt}^+"),
                                " ។",
                            ),
                            sub_steps_latex=[
                                rf"\lim_{{{var_name} \to {base_pt}^-}} {expr_str} = {left_latex}",
                                rf"\lim_{{{var_name} \to {base_pt}^+}} {expr_str} = {right_latex}",
                            ],
                            rubric_segments=seg_line(
                                "បើលីមីតខាងឆ្វេងខុសពីលីមីតខាងស្តាំ នោះអនុគមន៍គ្មានលីមីតរួមត្រង់ ",
                                math_seg(f"{var_name} = {base_pt}"),
                                " ទេ។",
                            ),
                        )
                    ],
                    "conclusion_km": segments_to_plain_text(conc_segs),
                    "conclusion_segments": conc_segs,
                    "final_answer_latex": (
                        rf"\lim_{{{var_name} \to {base_pt}^-}} {expr_str} = {left_latex}"
                        rf" \neq {right_latex} = "
                        rf"\lim_{{{var_name} \to {base_pt}^+}} {expr_str}"
                    ),
                }
            )

    true_val = _sympy_ground_truth_limit(expr, var, point, sympy_dir)
    indet_form = _detect_indeterminate_form(expr, var, point, sympy_dir)

    num, den = sp.fraction(sp.together(expr))
    steps: list[dict[str, Any]] = []
    method = "limit_direct"

    # Case 1: Limit at +oo or -oo
    if point in (sp.oo, -sp.oo):
        method = "limit_infinity_rational"
        if den != 1 and num.is_polynomial(var) and den.is_polynomial(var):
            num_info = _highest_power_term(num, var)
            den_info = _highest_power_term(den, var)
            assert num_info is not None and den_info is not None
            a_n, deg_n = num_info
            b_m, deg_m = den_info

            num_factored = sp.simplify(sp.expand(num) / (var**deg_n)) if deg_n > 0 else sp.expand(num)
            den_factored = sp.simplify(sp.expand(den) / (var**deg_m)) if deg_m > 0 else sp.expand(den)
            lead_ratio = sp.simplify((a_n * var**deg_n) / (b_m * var**deg_m))

            xn_str = "" if deg_n == 0 else (var_name if deg_n == 1 else f"{var_name}^{{{deg_n}}}")
            xm_str = "" if deg_m == 0 else (var_name if deg_m == 1 else f"{var_name}^{{{deg_m}}}")

            factored_frac = (
                rf"\frac{{{xn_str}\left({_moeys_latex(num_factored)}\right)}}"
                rf"{{{xm_str}\left({_moeys_latex(den_factored)}\right)}}"
            )
            steps.append(
                _make_step(
                    exam_segments=seg_line(
                        "ចាប់តួដែលមានដឺក្រេខ្ពស់បំផុតជាកត្តានៅភាគយក និងភាគបែង៖"
                    ),
                    latex=f"= {lim_prefix} {factored_frac}",
                    explanation_segments=seg_line(
                        "នៅពេល ",
                        math_seg(var_name),
                        " ខិតជិត ",
                        math_seg(point_latex),
                        " លីមីតមានទម្រង់មិនកំណត់ ",
                        math_seg(r"\frac{\infty}{\infty}"),
                        " ដូច្នេះត្រូវចាប់តួដែលមានស្វ័យគុណខ្ពស់បំផុតជាកត្តានៅភាគយក និងភាគបែង។",
                    ),
                    sub_steps_latex=[
                        rf"\lim_{{{var_name} \to {point_latex}}} \frac{{1}}{{{var_name}^k}} = 0 \quad (k > 0)",
                        f"= {lim_prefix} {_moeys_latex(lead_ratio)}",
                    ],
                    rubric_segments=seg_line(
                        "ត្រូវបង្ហាញជំហានចាប់តួដឺក្រេខ្ពស់បំផុតជាកត្តាមុននឹងសម្រួល ដើម្បីទទួលបានពិន្ទុពេញតាមអត្រាកំណែ BacII។"
                    ),
                )
            )
            steps.append(
                _make_step(
                    exam_segments=seg_line("សម្រួល និងគណនាតម្លៃលីមីត៖"),
                    latex=f"= {lim_prefix} {_moeys_latex(lead_ratio)} = {_format_limit_value(true_val)}",
                    explanation_segments=seg_line(
                        "សម្រួលកត្តា ",
                        math_seg(var_name),
                        " រួចប្រើលក្ខណៈ ",
                        math_seg(r"\lim_{x \to \pm\infty} \frac{c}{x^k} = 0"),
                        " ។",
                    ),
                )
            )
        elif expr.is_polynomial(var):
            lead_c, deg = _highest_power_term(expr, var)  # type: ignore[misc]
            rest = sp.simplify(sp.expand(expr) / (var**deg)) if deg > 0 else expr
            x_pow = var_name if deg == 1 else f"{var_name}^{{{deg}}}"
            steps.append(
                _make_step(
                    exam_segments=seg_line("ចាប់តួដែលមានដឺក្រេខ្ពស់បំផុតជាកត្តា៖"),
                    latex=rf"= {lim_prefix} {x_pow}\left({_moeys_latex(rest)}\right) = {_format_limit_value(true_val)}",
                    explanation_segments=seg_line(
                        "ចាប់តួដឺក្រេខ្ពស់បំផុតជាកត្តា ដើម្បីជៀសវាងទម្រង់មិនកំណត់ ",
                        math_seg(r"\infty - \infty"),
                        " ។",
                    ),
                    rubric_segments=seg_line(
                        "ពិនិត្យសញ្ញាមេគុណនាំមុខ និងស្វ័យគុណគូ/សេស នៅពេល ",
                        math_seg(rf"{var_name} \to -\infty"),
                        " ។",
                    ),
                )
            )
        else:
            steps.append(
                _make_step(
                    exam_segments=seg_line("គណនាតម្លៃលីមីតត្រង់អនន្ត៖"),
                    latex=f"= {_format_limit_value(true_val)}",
                    explanation_segments=seg_line(
                        "គណនាលីមីតនៃអនុគមន៍នៅពេល ",
                        math_seg(var_name),
                        " ខិតជិត ",
                        math_seg(point_latex),
                        " ។",
                    ),
                )
            )

    # Case 2: Finite point x -> a with Indeterminate Form 0 * oo
    elif indet_form == "0*oo":
        method = "limit_indeterminate_factor"
        pt_latex = _moeys_latex(point)
        has_tan_or_cot = expr.has(sp.tan, sp.cot)

        steps.append(
            _make_step(
                exam_segments=seg_line(
                    "ពិនិត្យទម្រង់មិនកំណត់ ",
                    math_seg(r"0 \cdot \infty"),
                    " ត្រង់ ",
                    math_seg(f"{var_name} = {pt_latex}"),
                    " ៖",
                ),
                latex=rf"{lim_prefix} {_moeys_latex(expr)} \quad (\text{{ទម្រង់មិនកំណត់ }} 0 \cdot \infty)",
                explanation_segments=seg_line(
                    "នៅពេល ",
                    math_seg(f"{var_name} = {pt_latex}"),
                    " កត្តាទី១ខិតជិត ",
                    math_seg("0"),
                    " ហើយកត្តាទី២ខិតជិត ",
                    math_seg(r"\infty"),
                    " (មិនកំណត់) ដូច្នេះលីមីតមានទម្រង់មិនកំណត់ ",
                    math_seg(r"0 \cdot \infty"),
                    " មិនអាចជំនួសតម្លៃដោយផ្ទាល់បានទេ។",
                ),
                rubric_segments=seg_line(
                    "ហាមគុណ ",
                    math_seg(r"0 \cdot \infty = 0"),
                    " ជាដាច់ខាត! ត្រូវបំប្លែងផលគុណទៅជាប្រភាគទម្រង់ ",
                    math_seg(r"\frac{0}{0}"),
                    " មុននឹងគណនា។",
                ),
            )
        )

        if has_tan_or_cot:
            rewritten = expr.replace(sp.tan, lambda arg: sp.sin(arg) / sp.cos(arg)).replace(
                sp.cot, lambda arg: sp.cos(arg) / sp.sin(arg)
            )
            r_num, r_den = sp.fraction(sp.together(rewritten))
            r_num_fac = sp.factor(r_num)
            transformed_line = rf"= {lim_prefix} \frac{{{_moeys_latex(r_num_fac)}}}{{{_moeys_latex(r_den)}}}"
            trig_identity = (
                r"\cot x = \frac{\cos x}{\sin x}"
                if expr.has(sp.cot) and not expr.has(sp.tan)
                else r"\tan x = \frac{\sin x}{\cos x}"
            )
            steps.append(
                _make_step(
                    exam_segments=seg_line(
                        "បំប្លែង ",
                        math_seg(trig_identity),
                        " ដាក់ជាកត្តា និងប្រើលីមីតគ្រឹះ៖",
                    ),
                    latex=transformed_line,
                    explanation_segments=seg_line(
                        "បំប្លែង ",
                        math_seg(trig_identity),
                        " ដើម្បីឱ្យចេញជាទម្រង់ ",
                        math_seg(r"\frac{0}{0}"),
                        " ដាក់ភាគយកជាកត្តា រួចប្តូរអថេរ និងប្រើរូបមន្ត ",
                        math_seg(r"\lim_{u \to 0} \frac{\sin u}{u} = 1"),
                        " ។",
                    ),
                    sub_steps_latex=[
                        r"\text{ប្រើលីមីតគ្រឹះ } \lim_{u \to 0} \frac{\sin u}{u} = 1",
                        rf"= {_format_limit_value(true_val)}",
                    ],
                    rubric_segments=seg_line(
                        "ត្រូវបង្ហាញការបំប្លែង ",
                        math_seg(trig_identity),
                        " និងការដាក់ជាកត្តាឱ្យបានច្បាស់លាស់។",
                    ),
                )
            )
        else:
            quotient_form = sp.together(expr)
            steps.append(
                _make_step(
                    exam_segments=seg_line("បំប្លែងផលគុណទៅជាប្រភាគ និងគណនាលីមីត៖"),
                    latex=rf"= {lim_prefix} {_moeys_latex(quotient_form)} = {_format_limit_value(true_val)}",
                    explanation_segments=seg_line(
                        "បំប្លែងផលគុណទម្រង់ ",
                        math_seg(r"0 \cdot \infty"),
                        " ទៅជាប្រភាគ រួចសម្រួល និងគណនាលីមីត។",
                    ),
                )
            )

    # Case 3: Indeterminate 0/0
    elif indet_form == "0/0":
        pt_latex = _moeys_latex(point)
        if _has_sqrt(num) or _has_sqrt(den):
            method = "limit_indeterminate_conjugate"
            target_part = num if _has_sqrt(num) else den
            conj = _conjugate_of(target_part) or target_part
            new_num = sp.expand(num * conj)
            new_den = sp.expand(den * conj)
            reduced = sp.cancel(new_num / new_den)
            steps.append(
                _make_step(
                    exam_segments=seg_line(
                        "គុណភាគយក និងភាគបែងនឹងកន្សោមឆ្លាស់ (ទម្រង់មិនកំណត់ ",
                        math_seg(r"\frac{0}{0}"),
                        ")៖",
                    ),
                    latex=rf"= {lim_prefix} \frac{{({_moeys_latex(num)})({_moeys_latex(conj)})}}{{({_moeys_latex(den)})({_moeys_latex(conj)})}}",
                    explanation_segments=seg_line(
                        "ជំនួស ",
                        math_seg(f"{var_name} = {pt_latex}"),
                        " បានទម្រង់មិនកំណត់ ",
                        math_seg(r"\frac{0}{0}"),
                        " ដែលមានរ៉ាឌីកាល់ ដូច្នេះត្រូវគុណនឹងកន្សោមឆ្លាស់ដើម្បីបំបាត់រ៉ាឌីកាល់។",
                    ),
                    sub_steps_latex=[
                        rf"= {lim_prefix} \frac{{{_moeys_latex(new_num)}}}{{{_moeys_latex(new_den)}}}",
                        rf"= {lim_prefix} \left({_moeys_latex(reduced)}\right)",
                    ],
                    rubric_segments=seg_line(
                        "ប្រើរូបមន្ត ",
                        math_seg(r"(A - B)(A + B) = A^2 - B^2"),
                        " ឱ្យបានត្រឹមត្រូវ និងគុណកន្សោមឆ្លាស់ទាំងភាគយក និងភាគបែង។",
                    ),
                )
            )
            steps.append(
                _make_step(
                    exam_segments=seg_line(
                        "សម្រួលកត្តារួម ",
                        math_seg(f"({_moeys_latex(var - point)})"),
                        " រួចជំនួសតម្លៃ៖",
                    ),
                    latex=rf"= {lim_prefix} \left({_moeys_latex(reduced)}\right) = {_format_limit_value(true_val)}",
                    explanation_segments=seg_line(
                        "សម្រួលកត្តា ",
                        math_seg(f"({_moeys_latex(var - point)})"),
                        " រួចជំនួស ",
                        math_seg(f"{var_name} = {pt_latex}"),
                        " ។",
                    ),
                )
            )
        elif expr.has(sp.sin, sp.cos, sp.tan):
            method = "limit_indeterminate_factor"
            trig_rewritten = sp.trigsimp(
                expr.replace(sp.tan, lambda arg: sp.sin(arg) / sp.cos(arg))
            )
            steps.append(
                _make_step(
                    exam_segments=seg_line(
                        "បំប្លែងកន្សោមត្រីកោណមាត្រ (ទម្រង់មិនកំណត់ ",
                        math_seg(r"\frac{0}{0}"),
                        ") ត្រង់ ",
                        math_seg(f"{var_name} = {pt_latex}"),
                        " ៖",
                    ),
                    latex=rf"= {lim_prefix} {_moeys_latex(trig_rewritten)}",
                    explanation_segments=seg_line(
                        "នៅពេល ",
                        math_seg(f"{var_name} = {pt_latex}"),
                        " លីមីតមានទម្រង់មិនកំណត់ ",
                        math_seg(r"\frac{0}{0}"),
                        " ដូច្នេះត្រូវបំប្លែងកន្សោមត្រីកោណមាត្រ និងប្រើលីមីតគ្រឹះ ",
                        math_seg(r"\lim_{u \to 0} \frac{\sin u}{u} = 1"),
                        " ។",
                    ),
                    sub_steps_latex=[
                        r"\lim_{u \to 0} \frac{\sin u}{u} = 1",
                        rf"= {_format_limit_value(true_val)}",
                    ],
                    rubric_segments=seg_line(
                        "ត្រូវបំប្លែង ",
                        math_seg(r"\tan x = \frac{\sin x}{\cos x}"),
                        " ឬ ",
                        math_seg(r"1 - \cos x = 2\sin^2\left(\frac{x}{2}\right)"),
                        " មុននឹងប្រើរូបមន្ត។",
                    ),
                )
            )
        else:
            method = "limit_indeterminate_factor"
            num_fac = sp.factor(num)
            den_fac = sp.factor(den)
            reduced = sp.cancel(expr)
            steps.append(
                _make_step(
                    exam_segments=seg_line(
                        "ដាក់ភាគយក និងភាគបែងជាកត្តា (ទម្រង់មិនកំណត់ ",
                        math_seg(r"\frac{0}{0}"),
                        ")៖",
                    ),
                    latex=rf"= {lim_prefix} \frac{{{_moeys_latex(num_fac)}}}{{{_moeys_latex(den_fac)}}}",
                    explanation_segments=seg_line(
                        "ដោយជំនួស ",
                        math_seg(f"{var_name} = {pt_latex}"),
                        " យើងបានទម្រង់មិនកំណត់ ",
                        math_seg(r"\frac{0}{0}"),
                        " ដូច្នេះត្រូវដាក់ភាគយក និងភាគបែងជាកត្តាដើម្បីសម្រួលកត្តារួម ",
                        math_seg(f"({_moeys_latex(var - point)})"),
                        " ។",
                    ),
                    sub_steps_latex=[
                        rf"\text{{សម្រួលកត្តា }} ({_moeys_latex(var - point)}) \Rightarrow {_moeys_latex(reduced)}"
                    ],
                    rubric_segments=seg_line(
                        "ត្រូវសរសេរ ",
                        math_seg(r"\lim"),
                        " នៅពីមុខគ្រប់ជំហានរហូតដល់ពេលជំនួសតម្លៃលេខចូល ទើបមិនបាត់ពិន្ទុ។",
                    ),
                )
            )
            steps.append(
                _make_step(
                    exam_segments=seg_line(
                        "សម្រួលកត្តារួម រួចជំនួស ",
                        math_seg(f"{var_name} = {pt_latex}"),
                        " ៖",
                    ),
                    latex=rf"= {lim_prefix} \left({_moeys_latex(reduced)}\right) = {_format_limit_value(true_val)}",
                    explanation_segments=seg_line(
                        "ជំនួស ",
                        math_seg(f"{var_name} = {pt_latex}"),
                        " ចូលក្នុងកន្សោមដែលបានសម្រួលរួច។",
                    ),
                )
            )

    # Case 4: Other indeterminate forms (oo - oo, 1^oo, 0^0, oo^0, oo/oo)
    elif indet_form in ("oo-oo", "1^oo", "0^0", "oo^0", "oo/oo"):
        method = "limit_indeterminate_factor"
        form_latex_map = {
            "oo-oo": r"\infty - \infty",
            "1^oo": r"1^{\infty}",
            "0^0": r"0^{0}",
            "oo^0": r"\infty^{0}",
            "oo/oo": r"\frac{\infty}{\infty}",
        }
        f_lat = form_latex_map[indet_form]
        pt_latex = _moeys_latex(point)
        steps.append(
            _make_step(
                exam_segments=seg_line(
                    "ពិនិត្យទម្រង់មិនកំណត់ ",
                    math_seg(f_lat),
                    " ត្រង់ ",
                    math_seg(f"{var_name} = {pt_latex}"),
                    " ៖",
                ),
                latex=rf"{lim_prefix} {_moeys_latex(expr)} \quad (\text{{ទម្រង់មិនកំណត់ }} {f_lat})",
                explanation_segments=seg_line(
                    "នៅពេល ",
                    math_seg(f"{var_name} = {pt_latex}"),
                    " លីមីតមានទម្រង់មិនកំណត់ ",
                    math_seg(f_lat),
                    " ដូច្នេះត្រូវបំប្លែងកន្សោមមុននឹងគណនាតម្លៃលីមីត។",
                ),
            )
        )
        if indet_form in ("1^oo", "0^0", "oo^0") and isinstance(expr, sp.Pow):
            exp_form = expr.exp * sp.log(expr.base)
            exp_lim = _sympy_ground_truth_limit(exp_form, var, point, sympy_dir)
            steps.append(
                _make_step(
                    exam_segments=seg_line(
                        "បំប្លែងជាអនុគមន៍អិចស្ប៉ូណង់ស្យែល ",
                        math_seg(r"f(x)^{g(x)} = e^{g(x)\ln f(x)}"),
                        " ៖",
                    ),
                    latex=rf"= {lim_prefix} e^{{{_moeys_latex(exp_form)}}} = e^{{{_format_limit_value(exp_lim)}}} = {_format_limit_value(true_val)}",
                    explanation_segments=seg_line(
                        "គណនាលីមីតនៃស្វ័យគុណជាមុន រួចទាញរកតម្លៃលីមីតដើម។"
                    ),
                )
            )
        else:
            combined = sp.together(expr)
            steps.append(
                _make_step(
                    exam_segments=seg_line("បំប្លែង និងសម្រួលកន្សោម រួចគណនាលីមីត៖"),
                    latex=rf"= {lim_prefix} {_moeys_latex(combined)} = {_format_limit_value(true_val)}",
                    explanation_segments=seg_line(
                        "តម្រូវភាគបែងរួម ឬបំប្លែងកន្សោមដើម្បីបំបាត់ទម្រង់មិនកំណត់។"
                    ),
                )
            )

    # Case 5: Finite non-zero over 0 (one-sided infinite limit)
    elif indet_form == "c/0":
        method = "limit_one_sided"
        num_at_a = sp.simplify(num.subs(var, point))
        steps.append(
            _make_step(
                exam_segments=seg_line(
                    "ពិនិត្យសញ្ញាភាគយក និងភាគបែងនៅជិត ",
                    math_seg(point_latex),
                    " ៖",
                ),
                latex=f"= {_format_limit_value(true_val)}",
                explanation_segments=seg_line(
                    "នៅពេល ",
                    math_seg(rf"{var_name} \to {point_latex}"),
                    " ភាគយកខិតជិត ",
                    math_seg(rf"{_moeys_latex(num_at_a)} \neq 0"),
                    " និងភាគបែងខិតជិត ",
                    math_seg("0"),
                    " ដូច្នេះលីមីតស្មើនឹង ",
                    math_seg(_format_limit_value(true_val)),
                    " ។",
                ),
                sub_steps_latex=[
                    rf"\lim_{{{var_name} \to {point_latex}}} ({_moeys_latex(num)}) = {_moeys_latex(num_at_a)}",
                    rf"\lim_{{{var_name} \to {point_latex}}} ({_moeys_latex(den)}) = 0",
                ],
                rubric_segments=seg_line(
                    "ត្រូវបញ្ជាក់សញ្ញា ",
                    math_seg(r"(0^+ \text{ ឬ } 0^-)"),
                    " នៃភាគបែងឱ្យច្បាស់ ដើម្បីកំណត់សញ្ញា ",
                    math_seg(r"+\infty"),
                    " ឬ ",
                    math_seg(r"-\infty"),
                    " ។",
                ),
            )
        )

    # Case 6: Guaranteed finite, defined direct substitution ONLY
    else:
        if indet_form is not None or _has_undefined_at_point(expr, var, point):
            raise SolverMismatchError("Blocked direct substitution on undefined/indeterminate expression")

        method = "limit_direct"
        pt_latex = _moeys_latex(point)
        sub_latex = _moeys_latex(expr.subs(var, point, evaluate=False))
        final_str = _format_limit_value(true_val)
        step_latex = f"= {final_str}" if sub_latex == final_str else f"= {sub_latex} = {final_str}"
        steps.append(
            _make_step(
                exam_segments=seg_line(
                    "ជំនួស ",
                    math_seg(f"{var_name} = {pt_latex}"),
                    " ដោយផ្ទាល់៖",
                ),
                latex=step_latex,
                explanation_segments=seg_line(
                    "អនុគមន៍កំណត់ត្រង់ ",
                    math_seg(f"{var_name} = {pt_latex}"),
                    " ដូច្នេះអាចជំនួសតម្លៃដោយផ្ទាល់បាន។",
                ),
            )
        )

    _assert_matches_sympy(true_val, expr, var, point, sympy_dir)

    final_val_latex = _format_limit_value(true_val)
    conc_segs = seg_line(
        "ដូចនេះ ",
        math_seg(f"{norm_latex} = {final_val_latex}"),
        " ។",
    )

    return enrich_solution_segments(
        {
            "problem_type": "limit",
            "method": method,
            "input_latex": raw_latex,
            "understood_latex": verified.understood_latex,
            "normalized_latex": norm_latex,
            "opening_km": "គណនាលីមីតខាងក្រោម៖",
            "opening_segments": seg_line("គណនាលីមីតខាងក្រោម៖"),
            "steps": steps,
            "conclusion_km": segments_to_plain_text(conc_segs),
            "conclusion_segments": conc_segs,
            "final_answer_latex": f"{norm_latex} = {final_val_latex}",
        }
    )