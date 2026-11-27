from dataclasses import dataclass
import sympy as sp
from app.models.schemas import ErrorCode, SolutionStep, SolveResponse
from app.services.quadratic import SolverError


@dataclass(frozen=True)
class ParsedSystemLinear:
    a1: sp.Expr
    b1: sp.Expr
    c1: sp.Expr
    a2: sp.Expr
    b2: sp.Expr
    c2: sp.Expr
    raw_eq1: str
    raw_eq2: str
    needs_rearrangement: bool
    raw_latex: str


def _fmt_signed_term(coeff: sp.Expr, var_latex: str = "", is_first: bool = True) -> str:
    if coeff == 0:
        return ""
    sign = "-" if coeff.is_negative else ("" if is_first else "+")
    abs_c = sp.Abs(coeff)
    if var_latex:
        mag = var_latex if abs_c == 1 else f"{sp.latex(abs_c)}{var_latex}"
    else:
        mag = sp.latex(abs_c)
    if is_first:
        return f"-{mag}" if coeff.is_negative else mag
    return f"{sign} {mag}"


def _fmt_linear_eq(a: sp.Expr, b: sp.Expr, c: sp.Expr) -> str:
    parts: list[str] = []
    if a != 0:
        parts.append(_fmt_signed_term(a, "x", is_first=True))
    if b != 0:
        parts.append(_fmt_signed_term(b, "y", is_first=len(parts) == 0))
    lhs_str = " ".join(parts) if parts else "0"
    return f"{lhs_str} = {sp.latex(c)}"


def _fmt_isolated_rhs(const_term: sp.Expr, other_coeff: sp.Expr, other_var: str) -> str:
    if other_coeff == 0:
        return sp.latex(const_term)
    if const_term == 0:
        return _fmt_signed_term(other_coeff, other_var, is_first=True)
    return f"{sp.latex(const_term)} {_fmt_signed_term(other_coeff, other_var, is_first=False)}"


def _fmt_cases(eq1: str, eq2: str, numbered: bool = False) -> str:
    if numbered:
        return f"\\begin{{cases}} {eq1} & (1) \\\\ {eq2} & (2) \\end{{cases}}"
    return f"\\begin{{cases}} {eq1} \\\\ {eq2} \\end{{cases}}"


def _fmt_sub_val(val: sp.Expr) -> str:
    s = sp.latex(val)
    return f"\\left({s}\\right)" if "\\" in s else f"({s})"


def solve_system_linear(parsed: ParsedSystemLinear) -> SolveResponse:
    x, y = sp.symbols("x y")
    a1, b1, c1 = sp.simplify(parsed.a1), sp.simplify(parsed.b1), sp.simplify(parsed.c1)
    a2, b2, c2 = sp.simplify(parsed.a2), sp.simplify(parsed.b2), sp.simplify(parsed.c2)

    std_eq1 = _fmt_linear_eq(a1, b1, c1)
    std_eq2 = _fmt_linear_eq(a2, b2, c2)
    normalized_latex = _fmt_cases(parsed.raw_eq1, parsed.raw_eq2, numbered=False)

    steps: list[SolutionStep] = []
    step_id = 1

    # Step 1: Rearrange into standard form if needed, or label equations (1) and (2)
    if parsed.needs_rearrangement:
        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km="រៀបចំប្រព័ន្ធសមីការឱ្យទៅជាទម្រង់ស្តង់ដារ៖",
                math_latex=f"\\Leftrightarrow {_fmt_cases(std_eq1, std_eq2, numbered=True)}",
                explanation_km="ពន្លាត និងបោះតួអញ្ញាត x, y ទៅអង្គទីមួយ ព្រមទាំងតួថេរទៅអង្គទីពីរ រួចដាក់លេខសម្គាល់សមីការ (1) និង (2)។",
                sub_steps_latex=[normalized_latex, _fmt_cases(std_eq1, std_eq2, numbered=True)],
                rubric_tip_km="ត្រូវដាក់លេខសម្គាល់ (1) និង (2) ឱ្យច្បាស់លាស់ ដើម្បីងាយស្រួលយោងពេលជំនួស ឬបូកបំបាត់។",
            )
        )
    else:
        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km="តាងសមីការនីមួយៗដោយ (1) និង (2) ៖",
                math_latex=_fmt_cases(std_eq1, std_eq2, numbered=True),
                explanation_km="សរសេរប្រព័ន្ធសមីការក្នុងទម្រង់ស្តង់ដារ ax + by = c រួចដាក់លេខសម្គាល់ (1) និង (2)។",
                sub_steps_latex=[],
                rubric_tip_km="ការដាក់លេខសម្គាល់ (1) និង (2) ជួយឱ្យសម្រាយបញ្ជាក់មានរបៀបរៀបរយតាមអត្រាកំណែ MoEYS។",
            )
        )
    step_id += 1

    # Check determinant D = a1*b2 - a2*b1 for degenerate systems
    det = sp.simplify(a1 * b2 - a2 * b1)
    if det == 0:
        # Compare scaled constants: a2*c1 - a1*c2 and b2*c1 - b1*c2
        diff_ac = sp.simplify(a2 * c1 - a1 * c2)
        diff_bc = sp.simplify(b2 * c1 - b1 * c2)
        if diff_ac != 0 or diff_bc != 0:
            steps.append(
                SolutionStep(
                    id=step_id,
                    exam_text_km="បំបាត់អញ្ញាតទាំងពីរ យើងទទួលបានសមភាពមិនពិត៖",
                    math_latex="\\Rightarrow 0x + 0y = k \\quad (k \\neq 0)",
                    explanation_km="មេគុណនៃ x និង y សមាមាត្រគ្នា ប៉ុន្តែតួថេរមិនសមាមាត្រគ្នា មានន័យថាបន្ទាត់ទាំងពីរស្របគ្នា និងគ្មានចំណុចប្រសព្វទេ។",
                    sub_steps_latex=[],
                    rubric_tip_km="នៅពេលទទួលបាន 0 = k (ដែល k ≠ 0) ត្រូវសន្និដ្ឋានភ្លាមថាប្រព័ន្ធសមីការគ្មានចម្លើយ។",
                )
            )
            return SolveResponse(
                problem_type="linear_system",
                method="elimination",
                opening_km="ដោះស្រាយប្រព័ន្ធសមីការ៖",
                normalized_latex=normalized_latex,
                steps=steps,
                conclusion_km="ដូចនេះ ប្រព័ន្ធសមីការគ្មានចម្លើយទេ",
                final_answer_latex=None,
            )

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km="សមីការទាំងពីរសមមូលគ្នា (0x + 0y = 0)៖",
                math_latex="\\Leftrightarrow 0 = 0",
                explanation_km="សមីការ (1) និង (2) តាងឱ្យបន្ទាត់តែមួយត្រួតស៊ីគ្នា ដូច្នេះប្រព័ន្ធសមីការមានចម្លើយច្រើនរាប់មិនអស់។",
                sub_steps_latex=[],
                rubric_tip_km="ត្រូវបញ្ជាក់ឱ្យច្បាស់ថា «ប្រព័ន្ធសមីការមានចម្លើយច្រើនរាប់មិនអស់»។",
            )
        )
        return SolveResponse(
            problem_type="linear_system",
            method="elimination",
            opening_km="ដោះស្រាយប្រព័ន្ធសមីការ៖",
            normalized_latex=normalized_latex,
            steps=steps,
            conclusion_km="ដូចនេះ ប្រព័ន្ធសមីការមានចម្លើយច្រើនរាប់មិនអស់",
            final_answer_latex=None,
        )

    # Unique solution exists: compute exact values first
    x_val = sp.simplify((c1 * b2 - c2 * b1) / det)
    y_val = sp.simplify((a1 * c2 - a2 * c1) / det)

    # Choose Substitution if any coefficient is 1 or -1; otherwise Elimination
    unit_choices = [
        (1, "y", b1, a1, c1, "x"),
        (1, "x", a1, b1, c1, "y"),
        (2, "y", b2, a2, c2, "x"),
        (2, "x", a2, b2, c2, "y"),
    ]
    sub_pick = next((item for item in unit_choices if sp.Abs(item[2]) == 1), None)

    if sub_pick is not None:
        method = "substitution"
        src_eq_num, iso_var, iso_coeff, other_coeff, src_c, other_var = sub_pick
        target_eq_num = 2 if src_eq_num == 1 else 1

        # Express iso_var in terms of other_var: iso_var = (src_c - other_coeff*other_var) / iso_coeff
        rhs_const = sp.simplify(src_c / iso_coeff)
        rhs_other_coeff = sp.simplify(-other_coeff / iso_coeff)
        iso_rhs_latex = _fmt_isolated_rhs(rhs_const, rhs_other_coeff, other_var)
        eq3_latex = f"{iso_var} = {iso_rhs_latex}"

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km=f"តាមសមីការ ({src_eq_num}) ទាញរក {iso_var} ជាអនុគមន៍នៃ {other_var} ៖",
                math_latex=f"{eq3_latex} \\quad (3)",
                explanation_km=f"ដោយមេគុណនៃ {iso_var} ក្នុងសមីការ ({src_eq_num}) ស្មើ {sp.latex(iso_coeff)} យើងអាចទាញរក {iso_var} បានដោយគ្មានប្រភាគ។",
                sub_steps_latex=[std_eq1 if src_eq_num == 1 else std_eq2, eq3_latex],
                rubric_tip_km=f"ជ្រើសរើសទាញរកអញ្ញាតដែលមានមេគុណ 1 ឬ -1 ដើម្បីចៀសវាងប្រភាគស្មុគស្មាញក្នុងសមីការ (3)។",
            )
        )
        step_id += 1

        # Substitute (3) into target equation and solve for other_var
        t_a, t_b, t_c = (a2, b2, c2) if target_eq_num == 2 else (a1, b1, c1)
        t_iso_coeff = t_b if iso_var == "y" else t_a
        t_other_coeff = t_a if iso_var == "y" else t_b
        other_val = y_val if other_var == "y" else x_val

        # Build substituted equation display
        sub_part = f"({iso_rhs_latex})"
        if t_iso_coeff == 1:
            iso_term_sub = f"+ {sub_part}" if t_other_coeff != 0 else sub_part
        elif t_iso_coeff == -1:
            iso_term_sub = f"- {sub_part}"
        else:
            iso_term_sub = _fmt_signed_term(t_iso_coeff, sub_part, is_first=(t_other_coeff == 0))

        if iso_var == "y":
            first_term = _fmt_signed_term(t_a, "x", is_first=True)
            sub_eq_line = f"{first_term} {iso_term_sub} = {sp.latex(t_c)}".strip()
        else:
            second_term = _fmt_signed_term(t_b, "y", is_first=False)
            sub_eq_line = f"{iso_term_sub} {second_term} = {sp.latex(t_c)}".strip()

        combined_coeff = sp.simplify(t_other_coeff + t_iso_coeff * rhs_other_coeff)
        combined_rhs = sp.simplify(t_c - t_iso_coeff * rhs_const)
        coeff_var_str = other_var if combined_coeff == 1 else (f"-{other_var}" if combined_coeff == -1 else f"{sp.latex(combined_coeff)}{other_var}")

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km=f"ជំនួស (3) ចូលក្នុងសមីការ ({target_eq_num}) យើងបាន៖",
                math_latex=f"{sub_eq_line} \\Leftrightarrow {coeff_var_str} = {sp.latex(combined_rhs)} \\Leftrightarrow {other_var} = {sp.latex(other_val)}",
                explanation_km=f"ជំនួសកន្សោម {iso_var} ពីសមីការ (3) ចូលក្នុងសមីការ ({target_eq_num}) រួចពន្លាត និងដោះស្រាយរក {other_var}។",
                sub_steps_latex=[
                    sub_eq_line,
                    f"{coeff_var_str} = {sp.latex(combined_rhs)}",
                    f"{other_var} = {sp.latex(other_val)}",
                ],
                rubric_tip_km="កុំភ្លេចដាក់វង់ក្រចកជុំវិញកន្សោមដែលជំនួស ជាពិសេសនៅពេលមានសញ្ញាដក (-) នៅពីមុខ។",
            )
        )
        step_id += 1

        # Substitute other_val back into (3) to find iso_var
        iso_val = y_val if iso_var == "y" else x_val
        if rhs_other_coeff == 0:
            back_sub_line = f"{iso_var} = {sp.latex(iso_val)}"
        else:
            rhs_eval = _fmt_isolated_rhs(rhs_const, rhs_other_coeff, _fmt_sub_val(other_val))
            back_sub_line = f"{iso_var} = {rhs_eval} = {sp.latex(iso_val)}"

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km=f"ជំនួស {other_var} = {sp.latex(other_val)} ចូលក្នុងសមីការ (3) យើងបាន៖",
                math_latex=back_sub_line,
                explanation_km=f"យកតម្លៃ {other_var} ដែលរកឃើញទៅជំនួសក្នុងសមីការ (3) ដើម្បីគណនាតម្លៃ {iso_var}។",
                sub_steps_latex=[eq3_latex, back_sub_line],
                rubric_tip_km="ផ្ទៀងផ្ទាត់ចម្លើយ (x, y) ដោយជំនួសចូលសមីការដើមទាំងពីរឡើងវិញមុននឹងសន្និដ្ឋាន។",
            )
        )

    else:
        method = "elimination"
        # Eliminate y when possible (or x if b1 == 0 or b2 == 0)
        if b1 != 0 and b2 != 0:
            elim_var, keep_var = "y", "x"
            c_1, c_2 = b1, b2
            keep_val, elim_val = x_val, y_val
        else:
            elim_var, keep_var = "x", "y"
            c_1, c_2 = a1, a2
            keep_val, elim_val = y_val, x_val

        # Choose integer multipliers m1, m2 so m1*c_1 + m2*c_2 == 0
        lcm_val = sp.ilcm(int(sp.Abs(c_1)), int(sp.Abs(c_2))) if (c_1.is_integer and c_2.is_integer) else sp.Abs(c_1 * c_2)
        m1 = sp.simplify(lcm_val / sp.Abs(c_1))
        m2 = sp.simplify(lcm_val / sp.Abs(c_2))
        if (c_1 > 0 and c_2 > 0) or (c_1 < 0 and c_2 < 0):
            m2 = -m2

        na1, nb1, nc1 = sp.simplify(m1 * a1), sp.simplify(m1 * b1), sp.simplify(m1 * c1)
        na2, nb2, nc2 = sp.simplify(m2 * a2), sp.simplify(m2 * b2), sp.simplify(m2 * c2)

        scaled_eq1 = _fmt_linear_eq(na1, nb1, nc1)
        scaled_eq2 = _fmt_linear_eq(na2, nb2, nc2)

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km=f"គុណសមីការ (1) នឹង {sp.latex(m1)} និងសមីការ (2) នឹង {sp.latex(m2)} ដើម្បីបំបាត់ {elim_var} ៖",
                math_latex=f"\\Leftrightarrow {_fmt_cases(scaled_eq1, scaled_eq2, numbered=False)}",
                explanation_km=f"ធ្វើឱ្យមេគុណនៃ {elim_var} ក្នុងសមីការទាំងពីរក្លាយជាចំនួនផ្ទុយគ្នា ដើម្បីអាចបូកបំបាត់ {elim_var} បាន។",
                sub_steps_latex=[_fmt_cases(std_eq1, std_eq2, numbered=True), _fmt_cases(scaled_eq1, scaled_eq2, numbered=False)],
                rubric_tip_km="ត្រូវគុណគ្រប់តួទាំងអស់នៅអង្គទីមួយ និងអង្គទីពីរនៃសមីការនីមួយៗ (កុំភ្លេចគុណតួថេរនៅអង្គខាងស្តាំ)។",
            )
        )
        step_id += 1

        sum_coeff = sp.simplify(na1 + na2) if keep_var == "x" else sp.simplify(nb1 + nb2)
        sum_rhs = sp.simplify(nc1 + nc2)
        keep_term_str = keep_var if sum_coeff == 1 else (f"-{keep_var}" if sum_coeff == -1 else f"{sp.latex(sum_coeff)}{keep_var}")

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km=f"បូកសមីការទាំងពីរអង្គនឹងអង្គ យើងបាន៖",
                math_latex=f"{keep_term_str} = {sp.latex(sum_rhs)} \\Leftrightarrow {keep_var} = {sp.latex(keep_val)}",
                explanation_km=f"បូកអង្គខាងឆ្វេងនឹងអង្គខាងឆ្វេង និងអង្គខាងស្តាំនឹងអង្គខាងស្តាំ ដើម្បីបំបាត់ {elim_var} រួចទាញរក {keep_var}។",
                sub_steps_latex=[f"{keep_term_str} = {sp.latex(sum_rhs)}", f"{keep_var} = {sp.latex(keep_val)}"],
                rubric_tip_km="ផ្ទៀងផ្ទាត់សញ្ញាបូក និងដកឱ្យបានត្រឹមត្រូវនៅពេលបូកសមីការទាំងពីរ។",
            )
        )
        step_id += 1

        # Substitute keep_val into equation (1) to find elim_var
        if keep_var == "x":
            sub_eq1 = f"{_fmt_signed_term(a1, _fmt_sub_val(x_val), is_first=True)} {_fmt_signed_term(b1, 'y', is_first=False)} = {sp.latex(c1)}"
            rem_rhs = sp.simplify(c1 - a1 * x_val)
            rem_term = _fmt_signed_term(b1, "y", is_first=True)
        else:
            sub_eq1 = f"{_fmt_signed_term(a1, 'x', is_first=True)} {_fmt_signed_term(b1, _fmt_sub_val(y_val), is_first=False)} = {sp.latex(c1)}"
            rem_rhs = sp.simplify(c1 - b1 * y_val)
            rem_term = _fmt_signed_term(a1, "x", is_first=True)

        steps.append(
            SolutionStep(
                id=step_id,
                exam_text_km=f"ជំនួស {keep_var} = {sp.latex(keep_val)} ចូលក្នុងសមីការ (1) យើងបាន៖",
                math_latex=f"{sub_eq1} \\Leftrightarrow {rem_term} = {sp.latex(rem_rhs)} \\Leftrightarrow {elim_var} = {sp.latex(elim_val)}",
                explanation_km=f"យកតម្លៃ {keep_var} ទៅជំនួសក្នុងសមីការ (1) រួចដោះស្រាយរក {elim_var}។",
                sub_steps_latex=[std_eq1, sub_eq1, f"{rem_term} = {sp.latex(rem_rhs)}", f"{elim_var} = {sp.latex(elim_val)}"],
                rubric_tip_km="សរសេរចម្លើយចុងក្រោយជាគូលំដាប់ (x, y) ដោយដាក់តម្លៃ x មុន y ជានិច្ច។",
            )
        )

    # Cross-check against sympy.solve() as required by PLAN.md Section 5
    sympy_sol = sp.solve([a1 * x + b1 * y - c1, a2 * x + b2 * y - c2], (x, y), dict=True)
    if len(sympy_sol) != 1 or sympy_sol[0].get(x) != x_val or sympy_sol[0].get(y) != y_val:
        raise SolverError(
            ErrorCode.SOLVER_MISMATCH,
            "មានបញ្ហាក្នុងការផ្ទៀងផ្ទាត់ចម្លើយប្រព័ន្ធសមីការ សូមព្យាយាមម្តងទៀត។",
        )

    return SolveResponse(
        problem_type="linear_system",
        method=method,
        opening_km="ដោះស្រាយប្រព័ន្ធសមីការ៖",
        normalized_latex=normalized_latex,
        steps=steps,
        conclusion_km="ដូចនេះ ប្រព័ន្ធសមីការមានចម្លើយតែមួយគត់",
        final_answer_latex=f"(x, y) = \\left({sp.latex(x_val)}, \\; {sp.latex(y_val)}\\right)",
    )