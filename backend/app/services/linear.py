from dataclasses import dataclass
import sympy as sp
from app.models.schemas import ErrorCode, SolutionStep, SolveResponse
from app.services.quadratic import SolverError


@dataclass(frozen=True)
class ParsedLinear:
    lhs: sp.Expr
    rhs: sp.Expr
    a: sp.Expr  # coefficient of x in (lhs - rhs)
    b: sp.Expr  # constant term in (lhs - rhs), so ax + b = 0
    raw_latex: str


def _split_var_and_const(expr: sp.Expr, x: sp.Symbol) -> tuple[sp.Expr, sp.Expr]:
    expanded = sp.expand(expr)
    poly = sp.Poly(expanded, x)
    return sp.simplify(poly.nth(1)), sp.simplify(poly.nth(0))


def _format_signed_term(coeff: sp.Expr, var_latex: str = "", is_first: bool = True) -> str:
    if coeff == 0:
        return ""
    sign = "-" if coeff.is_negative else ("" if is_first else "+")
    abs_c = sp.Abs(coeff)
    if var_latex:
        mag = var_latex if abs_c == 1 else f"{sp.latex(abs_c)}{var_latex}"
    else:
        mag = sp.latex(abs_c)
    return f"{sign} {mag}".strip() if not is_first else (f"-{mag}" if coeff.is_negative else mag)


def solve_linear(parsed: ParsedLinear) -> SolveResponse:
    x = sp.Symbol("x")
    a = sp.simplify(parsed.a)
    b = sp.simplify(parsed.b)
    d = sp.simplify(-b)  # target form: a*x = d

    lhs_expanded = sp.expand(parsed.lhs)
    rhs_expanded = sp.expand(parsed.rhs)
    lhs_x, lhs_c = _split_var_and_const(lhs_expanded, x)
    rhs_x, rhs_c = _split_var_and_const(rhs_expanded, x)

    normalized_latex = f"{sp.latex(parsed.lhs)} = {sp.latex(parsed.rhs)}"
    steps: list[SolutionStep] = []
    step_id = 1

    # Step 1: Expand parentheses/fractions if LHS or RHS was not already expanded
    if parsed.lhs != lhs_expanded or parsed.rhs != rhs_expanded:
        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km="ពន្លាត និងសម្រួលកន្សោមនៅអង្គទាំងពីរ៖",
                math_latex=f"\\Leftrightarrow {sp.latex(lhs_expanded)} = {sp.latex(rhs_expanded)}",
                explanation_km="ពន្លាតវង់ក្រចក ឬគុណបំបាត់ភាគបែងនៅអង្គម្ខាងៗជាមុនសិន។",
                sub_steps_latex=[normalized_latex, f"{sp.latex(lhs_expanded)} = {sp.latex(rhs_expanded)}"],
                rubric_tip_km="ត្រូវសរសេរសញ្ញាសមមូល (⇔) នៅពីមុខគ្រប់ជំហានបំប្លែងសមីការ ដើម្បីកុំឱ្យបាត់ពិន្ទុតក្កវិទ្យា។",
            )
        )
        step_id += 1

    # Step 2: Move x-terms to LHS and constants to RHS (when needed)
    needs_transposition = (rhs_x != 0) or (lhs_c != 0)
    if needs_transposition:
        left_parts: list[str] = []
        if lhs_x != 0:
            left_parts.append(_format_signed_term(lhs_x, "x", is_first=True))
        if rhs_x != 0:
            left_parts.append(_format_signed_term(-rhs_x, "x", is_first=len(left_parts) == 0))
        left_str = " ".join(left_parts) if left_parts else "0"

        right_parts: list[str] = []
        if rhs_c != 0:
            right_parts.append(_format_signed_term(rhs_c, "", is_first=True))
        if lhs_c != 0:
            right_parts.append(_format_signed_term(-lhs_c, "", is_first=len(right_parts) == 0))
        right_str = " ".join(right_parts) if right_parts else "0"

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km="បោះតួមានអញ្ញាត x ទៅអង្គទីមួយ និងតួថេរទៅអង្គទីពីរ៖",
                math_latex=f"\\Leftrightarrow {left_str} = {right_str}",
                explanation_km="ប្រមូលតួដែលមានអញ្ញាត x មកអង្គខាងឆ្វេង និងចំនួនថេរទៅអង្គខាងស្តាំ ដោយប្តូរសញ្ញារាល់ពេលបោះឆ្លងសញ្ញាស្មើ (=)។",
                sub_steps_latex=[f"{sp.latex(lhs_expanded)} = {sp.latex(rhs_expanded)}", f"{left_str} = {right_str}"],
                rubric_tip_km="ប្រយ័ត្នភ្លេចប្តូរសញ្ញា (+ ទៅ - ឬ - ទៅ +) ពេលបោះតួឆ្លងសញ្ញាស្មើ (=)។",
            )
        )
        step_id += 1

    # Degenerate cases when a == 0 (e.g., 2x + 1 = 2x + 3 or 2(x + 1) = 2x + 2)
    if a == 0:
        if d != 0:
            steps.append(
                SolutionStep(
                    id=step_id,
                    exam_text_km=f"បង្រួមតួដូចគ្នា យើងបាន 0x = {sp.latex(d)} (មិនពិត)៖",
                    math_latex=f"\\Leftrightarrow 0x = {sp.latex(d)}",
                    explanation_km=f"គ្មានចំនួនពិត x ណាមួយដែលគុណនឹង 0 ស្មើនឹង {sp.latex(d)} ទេ ដូច្នេះសមីការគ្មានឫសឡើយ។",
                    sub_steps_latex=[],
                    rubric_tip_km="កុំចែកនឹង 0! នៅពេលមេគុណ x ស្មើ 0 ហើយអង្គខាងស្តាំខុសពី 0 ត្រូវសន្និដ្ឋានភ្លាមថាសមីការគ្មានឫស។",
                )
            )
            return SolveResponse(
                problem_type="linear_equation",
                method="linear_balance",
                opening_km="ដោះស្រាយសមីការ៖",
                normalized_latex=normalized_latex,
                steps=steps,
                conclusion_km="ដូច្នេះ សមីការគ្មានឫសទេ",
                final_answer_latex=None,
            )

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km="បង្រួមតួដូចគ្នា យើងបាន 0x = 0 (ពិតជានិច្ច)៖",
                math_latex="\\Leftrightarrow 0x = 0",
                explanation_km="គ្រប់ចំនួនពិត x ទាំងអស់សុទ្ធតែផ្ទៀងផ្ទាត់ 0x = 0 ដូច្នេះសមីការមានឫសច្រើនរាប់មិនអស់។",
                sub_steps_latex=[],
                rubric_tip_km="ត្រូវបញ្ជាក់ឱ្យច្បាស់ថា «សមីការមានឫសច្រើនរាប់មិនអស់ (គ្រប់ x ∈ ℝ)»។",
            )
        )
        return SolveResponse(
            problem_type="linear_equation",
            method="linear_balance",
            opening_km="ដោះស្រាយសមីការ៖",
            normalized_latex=normalized_latex,
            steps=steps,
            conclusion_km="ដូច្នេះ សមីការមានឫសច្រើនរាប់មិនអស់ (គ្រប់ x ∈ ℝ)",
            final_answer_latex=r"x \in \mathbb{R}",
        )

    ax_latex = "x" if a == 1 else ("-x" if a == -1 else f"{sp.latex(a)}x")

    if needs_transposition:
        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km="បង្រួមតួដូចគ្នានៅអង្គទាំងពីរ៖",
                math_latex=f"\\Leftrightarrow {ax_latex} = {sp.latex(d)}",
                explanation_km="គណនាផលបូក ឬផលដកមេគុណនៃ x និងចំនួនថេរនៅអង្គម្ខាងៗ។",
                sub_steps_latex=[],
                rubric_tip_km="ផ្ទៀងផ្ទាត់សញ្ញាបូក និងដកឱ្យបានត្រឹមត្រូវមុននឹងទាញរក x។",
            )
        )
        step_id += 1

    # Solve for x when a != 1
    root = sp.simplify(d / a)
    if a != 1:
        div_expr = f"\\frac{{{sp.latex(d)}}}{{{sp.latex(a)}}}"
        final_step_latex = (
            f"\\Leftrightarrow x = {div_expr} = {sp.latex(root)}"
            if div_expr != sp.latex(root)
            else f"\\Leftrightarrow x = {sp.latex(root)}"
        )
        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km="ទាញរកតម្លៃ x ៖",
                math_latex=final_step_latex,
                explanation_km=f"ចែកអង្គទាំងពីរនឹងមេគុណ {sp.latex(a)} ដើម្បីរកតម្លៃ x រួចសម្រួលប្រភាគ។",
                sub_steps_latex=[f"{ax_latex} = {sp.latex(d)}", f"x = {div_expr}", f"x = {sp.latex(root)}"],
                rubric_tip_km="ត្រូវសម្រួលប្រភាគជាទម្រង់ងាយស្រួលបំផុត (ប្រភាគមិនអាចសម្រួលបានតទៅទៀត) ដើម្បីទទួលបានពិន្ទុពេញ។",
            )
        )

    # Cross-check against sympy.solve()
    sympy_roots = sp.solve(sp.expand(parsed.lhs - parsed.rhs), x)
    if sympy_roots != [root]:
        raise SolverError(
            ErrorCode.SOLVER_MISMATCH,
            "មានបញ្ហាក្នុងការផ្ទៀងផ្ទាត់ចម្លើយ សូមព្យាយាមម្តងទៀត។",
        )

    return SolveResponse(
        problem_type="linear_equation",
        method="linear_balance",
        opening_km="ដោះស្រាយសមីការ៖",
        normalized_latex=normalized_latex,
        steps=steps,
        conclusion_km="ដូច្នេះ សមីការមានឫស",
        final_answer_latex=f"x = {sp.latex(root)}",
    )