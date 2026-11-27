from dataclasses import dataclass
import sympy as sp
from app.models.schemas import ErrorCode, SolutionStep, SolveResponse


@dataclass(frozen=True)
class ParsedQuadratic:
    a: sp.Expr
    b: sp.Expr
    c: sp.Expr
    needs_rearrangement: bool
    raw: str


class SolverError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


def _fmt_term(expr: sp.Expr) -> str:
    """Format a coefficient inside parentheses for clean substitution display."""
    s = sp.latex(expr)
    if expr.is_negative or "/" in s or "+" in s or "-" in s[1:]:
        return f"\\left({s}\\right)" if "\\" in s else f"({s})"
    return f"({s})"


def _sort_roots(r1: sp.Expr, r2: sp.Expr) -> tuple[sp.Expr, sp.Expr]:
    """Ensure x_1 < x_2 numerically even when a < 0."""
    if float(sp.N(r1)) <= float(sp.N(r2)):
        return r1, r2
    return r2, r1


def solve(parsed: ParsedQuadratic) -> SolveResponse:
    a = sp.simplify(parsed.a)
    b = sp.simplify(parsed.b)
    c = sp.simplify(parsed.c)

    if a == 0:
        raise SolverError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "សមីការនេះមិនមែនជាសមីការដឺក្រេទីពីរទេ ព្រោះមេគុណ a = 0។",
        )

    x = sp.Symbol("x")
    canonical_expr = sp.expand(a * x**2 + b * x + c)
    canonical_latex = f"{sp.latex(canonical_expr)} = 0"

    steps: list[SolutionStep] = []
    step_num = 1

    if parsed.needs_rearrangement:
        steps.append(
            SolutionStep(
                id=step_num,
                exam_text_km="សរសេរសមីការក្នុងទម្រង់ស្តង់ដារ ax² + bx + c = 0 ៖",
                math_latex=canonical_latex,
                explanation_km="ពន្លាត និងបោះគ្រប់តួទាំងអស់ទៅអង្គទីមួយ ដើម្បីទទួលបានទម្រង់ ax² + bx + c = 0។",
                sub_steps_latex=[],
                rubric_tip_km="ត្រូវប្តូរសញ្ញា (+ ទៅ - ឬ - ទៅ +) រាល់ពេលបោះតួឆ្លងសញ្ញាស្មើ (=)។",
            )
        )
        step_num += 1

    use_delta_prime = bool(b.is_integer and int(b) % 2 == 0 and b != 0)

    if use_delta_prime:
        method = "delta_prime"
        b_prime = sp.simplify(b / 2)
        disc = sp.simplify(b_prime**2 - a * c)
        disc_formula = (
            f"\\Delta' = b'^2 - ac = {_fmt_term(b_prime)}^2 - {_fmt_term(a)}{_fmt_term(c)} = {sp.latex(disc)}"
        )
        steps.append(
            SolutionStep(
                id=step_num,
                exam_text_km=f"ដោយ b = {sp.latex(b)} ជាចំនួនគូ យើងមាន b' = {sp.latex(b_prime)} នោះ៖",
                math_latex=disc_formula,
                explanation_km=f"ចែកមេគុណ b នឹង 2 ដើម្បីបាន b' = {sp.latex(b_prime)} រួចគណនាឌីសគ្រីមីណង់រួម Δ' = b'² - ac។",
                sub_steps_latex=[],
                rubric_tip_km="ការប្រើ Δ' ជួយកាត់បន្ថយលេខធំ និងបញ្ចៀសកំហុសសម្រួលប្រភាគនៅចុងបញ្ចប់។",
            )
        )
    else:
        method = "delta"
        disc = sp.simplify(b**2 - 4 * a * c)
        disc_formula = (
            f"\\Delta = b^2 - 4ac = {_fmt_term(b)}^2 - 4{_fmt_term(a)}{_fmt_term(c)} = {sp.latex(disc)}"
        )
        steps.append(
            SolutionStep(
                id=step_num,
                exam_text_km="រកឌីសគ្រីមីណង់ Δ ៖",
                math_latex=disc_formula,
                explanation_km=f"កំណត់មេគុណ a = {sp.latex(a)}, b = {sp.latex(b)}, c = {sp.latex(c)} រួចជំនួសចូលរូបមន្ត Δ = b² - 4ac។",
                sub_steps_latex=[],
                rubric_tip_km="ដាក់វង់ក្រចកជុំវិញចំនួនអវិជ្ជមានជានិច្ច ជាពិសេសពេលលើកជាការ៉េ (-b)²។",
            )
        )

    step_num += 1

    if disc > 0:
        sqrt_disc = sp.sqrt(disc)

        if use_delta_prime:
            b_prime = sp.simplify(b / 2)
            raw_r1 = sp.simplify((-b_prime - sqrt_disc) / a)
            raw_r2 = sp.simplify((-b_prime + sqrt_disc) / a)
            x1, x2 = _sort_roots(raw_r1, raw_r2)

            if x1 == raw_r1:
                formula_roots = (
                    f"x_1 = \\frac{{-b' - \\sqrt{{\\Delta'}}}}{{a}} = "
                    f"\\frac{{-{_fmt_term(b_prime)} - \\sqrt{{{sp.latex(disc)}}}}}{{{sp.latex(a)}}} = {sp.latex(x1)}, \\quad "
                    f"x_2 = \\frac{{-b' + \\sqrt{{\\Delta'}}}}{{a}} = "
                    f"\\frac{{-{_fmt_term(b_prime)} + \\sqrt{{{sp.latex(disc)}}}}}{{{sp.latex(a)}}} = {sp.latex(x2)}"
                )
            else:
                formula_roots = (
                    f"x_1 = \\frac{{-b' + \\sqrt{{\\Delta'}}}}{{a}} = "
                    f"\\frac{{-{_fmt_term(b_prime)} + \\sqrt{{{sp.latex(disc)}}}}}{{{sp.latex(a)}}} = {sp.latex(x1)}, \\quad "
                    f"x_2 = \\frac{{-b' - \\sqrt{{\\Delta'}}}}{{a}} = "
                    f"\\frac{{-{_fmt_term(b_prime)} - \\sqrt{{{sp.latex(disc)}}}}}{{{sp.latex(a)}}} = {sp.latex(x2)}"
                )
            title_roots = "ដោយ Δ' > 0 នោះសមីការមានឫសពីរផ្សេងគ្នា៖"
            exp_roots = "ជំនួសតម្លៃ b', √Δ' និង a ចូលក្នុងរូបមន្តឫសទាំងពីរ រួចសម្រួលជាទម្រង់ងាយស្រួលបំផុត។"
        else:
            raw_r1 = sp.simplify((-b - sqrt_disc) / (2 * a))
            raw_r2 = sp.simplify((-b + sqrt_disc) / (2 * a))
            x1, x2 = _sort_roots(raw_r1, raw_r2)

            if x1 == raw_r1:
                formula_roots = (
                    f"x_1 = \\frac{{-b - \\sqrt{{\\Delta}}}}{{2a}} = "
                    f"\\frac{{-{_fmt_term(b)} - \\sqrt{{{sp.latex(disc)}}}}}{{2{_fmt_term(a)}}} = {sp.latex(x1)}, \\quad "
                    f"x_2 = \\frac{{-b + \\sqrt{{\\Delta}}}}{{2a}} = "
                    f"\\frac{{-{_fmt_term(b)} + \\sqrt{{{sp.latex(disc)}}}}}{{2{_fmt_term(a)}}} = {sp.latex(x2)}"
                )
            else:
                formula_roots = (
                    f"x_1 = \\frac{{-b + \\sqrt{{\\Delta}}}}{{2a}} = "
                    f"\\frac{{-{_fmt_term(b)} + \\sqrt{{{sp.latex(disc)}}}}}{{2{_fmt_term(a)}}} = {sp.latex(x1)}, \\quad "
                    f"x_2 = \\frac{{-b - \\sqrt{{\\Delta}}}}{{2a}} = "
                    f"\\frac{{-{_fmt_term(b)} - \\sqrt{{{sp.latex(disc)}}}}}{{2{_fmt_term(a)}}} = {sp.latex(x2)}"
                )
            title_roots = "ដោយ Δ > 0 នោះសមីការមានឫសពីរផ្សេងគ្នា៖"
            exp_roots = "ជំនួសតម្លៃ b, √Δ និង 2a ចូលក្នុងរូបមន្តឫសទាំងពីរ រួចសម្រួលប្រភាគ។"

        steps.append(
            SolutionStep(
                id=step_num,
                exam_text_km=title_roots,
                math_latex=formula_roots,
                explanation_km=exp_roots,
                sub_steps_latex=[],
                rubric_tip_km="កុំភ្លេចសរសេររូបមន្តទូទៅមុនពេលជំនួសលេខ ដើម្បីទទួលបានពិន្ទុពេញតាមអត្រាកំណែ។",
            )
        )
        conclusion_km = "ដូចនេះ សមីការមានឫសពីរផ្សេងគ្នា"
        final_answer_latex = f"x_1 = {sp.latex(x1)}, \\; x_2 = {sp.latex(x2)}"

    elif disc == 0:
        if use_delta_prime:
            b_prime = sp.simplify(b / 2)
            x0 = sp.simplify(-b_prime / a)
            title_roots = "ដោយ Δ' = 0 នោះសមីការមានឫសឌុប៖"
            formula_roots = f"x_1 = x_2 = -\\frac{{b'}}{{a}} = -\\frac{{{sp.latex(b_prime)}}}{{{sp.latex(a)}}} = {sp.latex(x0)}"
        else:
            x0 = sp.simplify(-b / (2 * a))
            title_roots = "ដោយ Δ = 0 នោះសមីការមានឫសឌុប៖"
            formula_roots = f"x_1 = x_2 = -\\frac{{b}}{{2a}} = -\\frac{{{sp.latex(b)}}}{{2{_fmt_term(a)}}} = {sp.latex(x0)}"

        steps.append(
            SolutionStep(
                id=step_num,
                exam_text_km=title_roots,
                math_latex=formula_roots,
                explanation_km="នៅពេលឌីសគ្រីមីណង់ស្មើសូន្យ ឫសទាំងពីរមានតម្លៃស្មើគ្នា (ឫសឌុប)។",
                sub_steps_latex=[],
                rubric_tip_km="ត្រូវសរសេរ x₁ = x₂ ដើម្បីបញ្ជាក់ថាជាឫសឌុបនៃសមីការដឺក្រេទីពីរ។",
            )
        )
        conclusion_km = "ដូចនេះ សមីការមានឫសឌុប"
        final_answer_latex = f"x_1 = x_2 = {sp.latex(x0)}"

    else:
        symbol_label = "\\Delta'" if use_delta_prime else "\\Delta"
        title_label = "Δ'" if use_delta_prime else "Δ"
        steps.append(
            SolutionStep(
                id=step_num,
                exam_text_km=f"ដោយ {title_label} < 0 នោះសមីការគ្មានឫសក្នុងសំណុំចំនួនពិត ℝ ទេ។",
                math_latex=f"{symbol_label} = {sp.latex(disc)} < 0",
                explanation_km="នៅក្នុងសំណុំចំនួនពិត ℝ ឫសការ៉េនៃចំនួនអវិជ្ជមានមិនមានន័យទេ ដូច្នេះសមីការគ្មានឫសពិតឡើយ។",
                sub_steps_latex=[],
                rubric_tip_km="បញ្ជាក់ឱ្យច្បាស់ថា «គ្មានឫសក្នុងសំណុំចំនួនពិត ℝ» ព្រោះនៅថ្នាក់ទី១២ មានសំណុំចំនួនកុំផ្លិច។",
            )
        )
        conclusion_km = "ដូចនេះ សមីការគ្មានឫសក្នុងសំណុំចំនួនពិត ℝ ទេ"
        final_answer_latex = None

    return SolveResponse(
        problem_type="quadratic_equation",
        method=method,
        opening_km="ដោះស្រាយសមីការ៖",
        normalized_latex=canonical_latex,
        steps=steps,
        conclusion_km=conclusion_km,
        final_answer_latex=final_answer_latex,
    )