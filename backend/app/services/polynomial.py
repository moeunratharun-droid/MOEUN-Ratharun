from dataclasses import dataclass
import sympy as sp
from app.models.schemas import ErrorCode, SolutionStep, SolveResponse
from app.services.quadratic import SolverError


@dataclass(frozen=True)
class ParsedPolynomial:
    expr: sp.Expr
    expanded: sp.Expr
    mode: str  # "expand" | "factor"
    raw_latex: str


def _wrap_atom(term: sp.Expr) -> str:
    s = sp.latex(term)
    if term.is_Add or term.is_negative or "/" in s:
        return f"\\left({s}\\right)" if "\\" in s else f"({s})"
    if term.is_Mul and len(term.args) > 1:
        return f"({s})"
    return s


def _fmt_signed_binomial(coeff: sp.Expr, const: sp.Expr) -> str:
    """Format (coeff*x + const) cleanly."""
    x = sp.Symbol("x")
    return sp.latex(sp.Add(coeff * x, const, evaluate=False))


def _extract_common_factor(expr: sp.Expr, symbols: list[sp.Symbol]) -> tuple[sp.Expr, sp.Expr]:
    """Extract numeric GCD and lowest common powers of variables."""
    num_gcd, prim = sp.primitive(expr)
    common = num_gcd
    rem = prim

    for sym in symbols:
        poly = sp.Poly(rem, sym)
        monoms = poly.monoms()
        if monoms:
            min_deg = min(m[0] for m in monoms)
            if min_deg > 0:
                common = common * (sym**min_deg)
                rem = sp.expand(rem / (sym**min_deg))

    return sp.simplify(common), sp.expand(rem)


def _factor_quadratic_split(rem: sp.Expr, x: sp.Symbol) -> tuple[str, str, str] | None:
    """Factor ax^2 + bx + c by splitting the middle term (MoEYS Grade 8-9 method)."""
    if rem.free_symbols != {x} or len(sp.Add.make_args(rem)) != 3:
        return None
    poly = sp.Poly(rem, x)
    if poly.degree() != 2:
        return None

    a, b, c = poly.nth(2), poly.nth(1), poly.nth(0)
    if not (a.is_integer and b.is_integer and c.is_integer) or a <= 0:
        return None

    target_prod = int(a * c)
    target_sum = int(b)
    if target_prod == 0:
        return None

    limit = abs(target_prod)
    found: tuple[int, int] | None = None
    for d in range(1, int(limit**0.5) + 1):
        if limit % d == 0:
            for cand in (d, -d, limit // d, -(limit // d)):
                other = target_prod // cand
                if cand + other == target_sum:
                    found = (cand, other)
                    break
        if found:
            break

    if found is None:
        return None

    m1, m2 = sp.Integer(found[0]), sp.Integer(found[1])
    g1 = sp.gcd(a, m1)
    q1, q0 = sp.simplify(a / g1), sp.simplify(m1 / g1)

    g2 = sp.gcd(m2, c)
    if m2 < 0:
        g2 = -g2
    if sp.simplify(m2 / g2) != q1 or sp.simplify(c / g2) != q0:
        return None

    # Line 1: ax^2 + m1*x + m2*x + c
    t_ax2 = sp.latex(a * x**2)
    t_m1 = f"+ {sp.latex(m1 * x)}" if m1 > 0 else f"- {sp.latex(-m1 * x)}"
    t_m2 = f"+ {sp.latex(m2 * x)}" if m2 > 0 else f"- {sp.latex(-m2 * x)}"
    t_c = f"+ {sp.latex(c)}" if c > 0 else f"- {sp.latex(-c)}"
    split_line = f"{t_ax2} {t_m1} {t_m2} {t_c}"

    # Line 2: g1*x(q1*x + q0) + g2(q1*x + q0)
    inner_str = sp.latex(q1 * x + q0)
    g1x_str = sp.latex(g1 * x)
    g2_str = f"+ {sp.latex(g2)}({inner_str})" if g2 > 0 else f"- {sp.latex(-g2)}({inner_str})"
    group_line = f"{g1x_str}({inner_str}) {g2_str}"

    # Line 3: (q1*x + q0)(g1*x + g2)
    outer_str = sp.latex(g1 * x + g2)
    factored_line = f"({inner_str})({outer_str})"

    return split_line, group_line, factored_line


def _solve_expand(parsed: ParsedPolynomial) -> SolveResponse:
    expr = parsed.expr
    expanded = parsed.expanded
    normalized_latex = sp.latex(expr)
    final_latex = sp.latex(expanded)
    steps: list[SolutionStep] = []
    step_id = 1

    # Case 1: Square of a binomial (u ± v)^2
    if expr.is_Pow and expr.exp == 2 and expr.base.is_Add and len(expr.base.args) == 2:
        u, v = expr.base.args
        if u.is_negative and not v.is_negative:
            u, v = v, u
        if v.is_negative:
            b_pos = -v
            inter = f"{_wrap_atom(u)}^2 - 2{_wrap_atom(u)}{_wrap_atom(b_pos)} + {_wrap_atom(b_pos)}^2"
            id_name = "(a - b)² = a² - 2ab + b²"
        else:
            inter = f"{_wrap_atom(u)}^2 + 2{_wrap_atom(u)}{_wrap_atom(v)} + {_wrap_atom(v)}^2"
            id_name = "(a + b)² = a² + 2ab + b²"

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km=f"អនុវត្តរូបមន្តសមភាពគួរចងចាំ {id_name} ៖",
                math_latex=f"= {inter}",
                explanation_km=f"ជំនួសតួទីមួយ និងតួទីពីរចូលក្នុងរូបមន្ត {id_name} មុននឹងគណនាស្វ័យគុណ។",
                sub_steps_latex=[normalized_latex, inter],
                rubric_tip_km="កុំភ្លេចតួកណ្តាល 2ab! កំហុសញឹកញាប់បំផុតគឺសរសេរ (a + b)² = a² + b²។",
            )
        )
        step_id += 1

    # Case 2: Product of two binomials (u - v)(u + v) or (ax + b)(cx + d)
    elif expr.is_Mul and len(expr.args) == 2 and all(arg.is_Add and len(arg.args) == 2 for arg in expr.args):
        f1, f2 = expr.args
        u1, v1 = f1.args
        if u1.is_negative and not v1.is_negative:
            u1, v1 = v1, u1
        if sp.expand(f1 + f2) == 2 * u1:
            b_pos = sp.Abs(v1)
            inter = f"{_wrap_atom(u1)}^2 - {_wrap_atom(b_pos)}^2"
            steps.append(
                SolutionStep(
                    id=step_id,
                    exam_text_km="អនុវត្តរូបមន្ត (a - b)(a + b) = a² - b² ៖",
                    math_latex=f"= {inter}",
                    explanation_km="ដោយកន្សោមនេះមានរាង (a - b)(a + b) យើងអាចសរសេរជាផលដកនៃការ៉េ a² - b² បានភ្លាម។",
                    sub_steps_latex=[normalized_latex, inter],
                    rubric_tip_km="ប្រើរូបមន្ត (a - b)(a + b) = a² - b² ជួយកាត់បន្ថយជំហានគណនា និងបញ្ចៀសកំហុសសញ្ញា។",
                )
            )
            step_id += 1
        else:
            p_terms: list[str] = []
            for idx_a, ta in enumerate(f1.args):
                for idx_b, tb in enumerate(f2.args):
                    prod = ta * tb
                    if idx_a == 0 and idx_b == 0:
                        p_terms.append(sp.latex(prod))
                    elif prod.is_negative:
                        p_terms.append(f"- {sp.latex(-prod)}")
                    else:
                        p_terms.append(f"+ {sp.latex(prod)}")
            inter = " ".join(p_terms)
            if inter != final_latex:
                steps.append(
                    SolutionStep(
                        id=step_id,
                        exam_text_km="គុណពន្លាតតួនីមួយៗនៃពហុធា៖",
                        math_latex=f"= {inter}",
                        explanation_km="គុណតួនីមួយៗនៃកត្តាទីមួយនឹងគ្រប់តួនៃកត្តាទីពីរ ដោយគិតសញ្ញាឱ្យបានត្រឹមត្រូវ។",
                        sub_steps_latex=[normalized_latex, inter],
                        rubric_tip_km="ផ្ទៀងផ្ទាត់ផលគុណសញ្ញា (-) × (-) = (+) និង (-) × (+) = (-) គ្រប់តួ។",
                    )
                )
                step_id += 1

    # Case 3: Compound sum/difference of products/powers, e.g. (x + 2)^2 - (x - 1)(x + 3)
    elif expr.is_Add:
        part_strs: list[str] = []
        for idx, term in enumerate(sp.Add.make_args(expr)):
            exp_t = sp.expand(term)
            if idx == 0:
                part_strs.append(sp.latex(exp_t))
            elif exp_t.is_Mul and exp_t.args[0] == -1:
                part_strs.append(f"- {sp.latex(-exp_t)}")
            elif exp_t.is_negative:
                part_strs.append(f"- {sp.latex(-exp_t)}")
            else:
                part_strs.append(f"+ {sp.latex(exp_t)}")
        inter = " ".join(part_strs)
        if inter != final_latex:
            steps.append(
                SolutionStep(
                    id=step_id,
                    exam_text_km="ពន្លាតកន្សោមនីមួយៗ និងលុបវង់ក្រចក៖",
                    math_latex=f"= {inter}",
                    explanation_km="ពន្លាតផលគុណ ឬស្វ័យគុណនីមួយៗ រួចប្តូរសញ្ញាគ្រប់តួនៅខាងក្នុងវង់ក្រចកដែលមានសញ្ញាដក (-) នៅពីមុខ។",
                    sub_steps_latex=[normalized_latex, inter],
                    rubric_tip_km="ប្រយ័ត្នសញ្ញាដក (-) នៅពីមុខវង់ក្រចក! ត្រូវប្តូរសញ្ញាគ្រប់តួនៅខាងក្នុងពេលលុបវង់ក្រចក។",
                )
            )
            step_id += 1

    # Final step: Combine like terms and order by descending degree
    steps.append(
        SolutionStep(
            id=step_id,
            exam_text_km="បង្រួមតួដូចគ្នា និងតម្រៀបតាមស្វ័យគុណចុះ៖",
            math_latex=f"= {final_latex}",
            explanation_km="បូក ឬដកមេគុណនៃតួដែលមានស្វ័យគុណដូចគ្នា រួចតម្រៀបពីដឺក្រេខ្ពស់ទៅទាប។",
            sub_steps_latex=[],
            rubric_tip_km="ក្នុងទម្រង់ប្រឡង MoEYS ត្រូវតម្រៀបពហុធាតាមស្វ័យគុណចុះ (ឧ. ax² + bx + c) ជានិច្ច។",
        )
    )

    return SolveResponse(
        problem_type="polynomial",
        method="expand",
        opening_km="ពន្លាត និងបង្រួមកន្សោម៖",
        normalized_latex=normalized_latex,
        steps=steps,
        conclusion_km="ដូចនេះ កន្សោមពន្លាតគឺ",
        final_answer_latex=final_latex,
    )


def _solve_factor(parsed: ParsedPolynomial) -> SolveResponse:
    expr = parsed.expanded
    normalized_latex = sp.latex(parsed.expr)
    x = sp.Symbol("x")
    symbols = sorted(expr.free_symbols, key=lambda s: s.name)

    factored_full = sp.factor(expr)
    if sp.expand(factored_full - expr) != 0:
        raise SolverError(
            ErrorCode.SOLVER_MISMATCH,
            "មានបញ្ហាក្នុងការផ្ទៀងផ្ទាត់ការដាក់ជាកត្តា សូមព្យាយាមម្តងទៀត។",
        )

    steps: list[SolutionStep] = []
    step_id = 1

    common_factor, rem = _extract_common_factor(expr, symbols)
    has_common = common_factor != 1
    rem_factored = sp.factor(rem)
    can_factor_rem = rem_factored != rem

    # Cannot factor at all
    if not has_common and not can_factor_rem:
        steps.append(
            SolutionStep(
                id=1,
                exam_text_km="ពិនិត្យកត្តារួម និងរូបមន្តសមភាពគួរចងចាំ៖",
                math_latex=normalized_latex,
                explanation_km="ពហុធានេះគ្មានកត្តារួម និងមិនអាចបំបែកជាផលគុណកត្តាក្នុងសំណុំចំនួនសនិទានបានទេ។",
                sub_steps_latex=[],
                rubric_tip_km="ពិនិត្យមើលថាតើ Δ < 0 ឬគ្មានមេគុណរួម មុននឹងសន្និដ្ឋានថាមិនអាចដាក់ជាកត្តាបាន។",
            )
        )
        return SolveResponse(
            problem_type="polynomial",
            method="factor",
            opening_km="ដាក់កន្សោមជាផលគុណកត្តា៖",
            normalized_latex=normalized_latex,
            steps=steps,
            conclusion_km="ដូចនេះ ពហុធានេះមិនអាចដាក់ជាផលគុណកត្តាបន្តទៀតបានទេ",
            final_answer_latex=normalized_latex,
        )

    # Step 1: Extract common factor if present
    if has_common:
        common_step_latex = f"{sp.latex(common_factor)}({sp.latex(rem)})"
        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km=f"ដាក់ {sp.latex(common_factor)} ជាកត្តារួម៖",
                math_latex=f"= {common_step_latex}",
                explanation_km=f"រកតួចែករួមធំបំផុតនៃគ្រប់តួគឺ {sp.latex(common_factor)} រួចទាញវាចេញក្រៅវង់ក្រចក។",
                sub_steps_latex=[normalized_latex, common_step_latex],
                rubric_tip_km="ត្រូវពិនិត្យរកកត្តារួមមុនគេជានិច្ច មុននឹងសាកល្បងប្រើរូបមន្តសមភាពគួរចងចាំ។",
            )
        )
        step_id += 1

    # Step 2: Factor the remaining polynomial `rem` if possible
    if can_factor_rem:
        prefix = sp.latex(common_factor) if has_common else ""
        rem_terms = sp.Add.make_args(rem)
        rem_poly = sp.Poly(rem, *symbols)
        rem_deg = rem_poly.total_degree()

        # Check middle-term splitting for quadratic trinomials
        split_res = _factor_quadratic_split(rem, x) if (len(symbols) == 1 and x in symbols) else None

        if split_res is not None:
            split_line, group_line, factored_line = split_res
            if has_common:
                steps.append(
                    SolutionStep(
                        id=step_id,
                        exam_text_km="បំបែកតួកណ្តាលក្នុងវង់ក្រចក និងផ្តុំជាក្រុម៖",
                        math_latex=f"= {prefix}\\left[{split_line}\\right] = {prefix}\\left[{group_line}\\right]",
                        explanation_km="បំបែកតួកណ្តាល bx ជាផលបូកពីរតួដែលមានផលគុណមេគុណស្មើ ac រួចផ្តុំជាពីរក្រុមដើម្បីទាញកត្តារួម។",
                        sub_steps_latex=[split_line, group_line],
                        rubric_tip_km="ផ្ទៀងផ្ទាត់ថាកន្សោមក្នុងវង់ក្រចកទាំងពីរក្រុមដូចគ្នាបេះបិទ មុននឹងទាញជាកត្តារួម។",
                    )
                )
                step_id += 1
                final_latex = f"{prefix}{factored_line}"
            else:
                steps.append(
                    SolutionStep(
                        id=step_id,
                        exam_text_km="បំបែកតួកណ្តាល និងផ្តុំជាក្រុម៖",
                        math_latex=f"= {split_line} = {group_line}",
                        explanation_km="បំបែកតួកណ្តាល bx ជាផលបូកពីរតួដែលមានផលគុណមេគុណស្មើ ac រួចផ្តុំជាពីរក្រុមដើម្បីទាញកត្តារួម។",
                        sub_steps_latex=[normalized_latex, split_line, group_line],
                        rubric_tip_km="ផ្ទៀងផ្ទាត់ថាកន្សោមក្នុងវង់ក្រចកទាំងពីរក្រុមដូចគ្នាបេះបិទ មុននឹងទាញជាកត្តារួម។",
                    )
                )
                step_id += 1
                final_latex = factored_line

            steps.append(
                SolutionStep(
                    id=step_id,
                    exam_text_km="ទាញកត្តារួមចុងក្រោយ៖",
                    math_latex=f"= {final_latex}",
                    explanation_km="ទាញកត្តារួមនៃក្រុមទាំងពីរ ដើម្បីទទួលបានផលគុណកត្តាដឺក្រេទី១។",
                    sub_steps_latex=[],
                    rubric_tip_km="គុណពន្លាតចម្លើយចុងក្រោយក្នុងក្រដាសព្រាង ដើម្បីផ្ទៀងផ្ទាត់ថាត្រូវនឹងប្រធានដើម។",
                )
            )
        else:
            # Remarkable identities (a^2 - b^2, a^2 ± 2ab + b^2, a^3 ± b^3)
            if len(rem_terms) == 2 and rem_deg == 2:
                id_desc = "ប្រើរូបមន្តផលដកនៃការ៉េ a² - b² = (a - b)(a + b) ៖"
                tip_desc = "សរសេរតួថេរជាការ៉េ (ឧ. 9 = 3², 25 = 5²) ដើម្បីកំណត់ a និង b ឱ្យបានច្បាស់។"
            elif rem_factored.is_Pow and rem_factored.exp == 2:
                id_desc = "ប្រើរូបមន្តការ៉េនៃទ្វេធា a² ± 2ab + b² = (a ± b)² ៖"
                tip_desc = "ផ្ទៀងផ្ទាត់តួកណ្តាល 2ab ជាមុនសិន មុននឹងសរសេរជា (a ± b)²។"
            elif len(rem_terms) == 2 and rem_deg == 3:
                id_desc = "ប្រើរូបមន្តផលបូក ឬផលដកនៃគូប a³ ± b³ = (a ± b)(a² ∓ ab + b²) ៖"
                tip_desc = "ប្រយ័ត្នសញ្ញាក្នុងកត្តាទីពីរ (a² ∓ ab + b²) មានសញ្ញាផ្ទុយពីកត្តាទីមួយ ហើយគ្មានមេគុណ 2 នៅមុខ ab ទេ។"
            else:
                id_desc = "ដាក់កន្សោមក្នុងវង់ក្រចកជាផលគុណកត្តា៖"
                tip_desc = "ពិនិត្យមើលថាតើកត្តានីមួយៗមិនអាចបំបែកបន្តទៀតបានទេ។"

            final_latex = f"{prefix}{sp.latex(rem_factored)}" if has_common else sp.latex(rem_factored)
            steps.append(
                SolutionStep(
                    id=step_id,
                    exam_text_km=id_desc,
                    math_latex=f"= {final_latex}",
                    explanation_km="អនុវត្តរូបមន្តសមភាពគួរចងចាំ ដើម្បីបំបែកពហុធាជាផលគុណកត្តា។",
                    sub_steps_latex=[sp.latex(rem), sp.latex(rem_factored)],
                    rubric_tip_km=tip_desc,
                )
            )
    else:
        final_latex = f"{sp.latex(common_factor)}({sp.latex(rem)})"

    return SolveResponse(
        problem_type="polynomial",
        method="factor",
        opening_km="ដាក់កន្សោមជាផលគុណកត្តា៖",
        normalized_latex=normalized_latex,
        steps=steps,
        conclusion_km="ដូចនេះ ផលគុណកត្តាគឺ",
        final_answer_latex=final_latex,
    )


def solve_polynomial(parsed: ParsedPolynomial) -> SolveResponse:
    if parsed.mode == "expand":
        return _solve_expand(parsed)
    return _solve_factor(parsed)