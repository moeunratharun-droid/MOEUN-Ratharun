import re
import sympy as sp
from sympy.parsing.latex import parse_latex
from app.models.schemas import ErrorCode
from app.services.linear import ParsedLinear
from app.services.polynomial import ParsedPolynomial
from app.services.quadratic import ParsedQuadratic
from app.services.system_linear import ParsedSystemLinear


class ParseError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


def sanitize_latex(raw: str) -> str:
    s = raw.strip()
    for token in (r"\left", r"\right", r"\displaystyle", r"\textstyle", r"\quad", r"\qquad", r"\;", r"\,", r"\!"):
        s = s.replace(token, "")
    s = s.replace("−", "-").replace("–", "-").replace("—", "-")
    s = s.replace(r"\times", r"\cdot").replace("×", r"\cdot")
    s = s.replace(r"\dfrac", r"\frac").replace(r"\tfrac", r"\frac")
    s = re.sub(r"\)\s*\(", r")\\cdot(", s)
    return s.strip()


def _parse_system_equations(eq_strs: list[str], raw_latex: str) -> ParsedSystemLinear:
    if len(eq_strs) != 2:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "ប្រព័ន្ធសមីការត្រូវមានសមីការចំនួន ២ គត់។",
        )

    x, y = sp.symbols("x y")
    parsed_rows: list[tuple[sp.Expr, sp.Expr, sp.Expr, str, bool]] = []

    for eq_str in eq_strs:
        parts = eq_str.split("=")
        if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
            raise ParseError(
                ErrorCode.INVALID_LATEX,
                "សមីការនីមួយៗក្នុងប្រព័ន្ធសមីការត្រូវមានសញ្ញាស្មើ '=' មួយ និងមានកន្សោមទាំងសងខាង។",
            )

        lhs_str, rhs_str = parts[0].strip(), parts[1].strip()
        try:
            lhs = parse_latex(lhs_str, backend="lark")
            rhs = parse_latex(rhs_str, backend="lark")
        except Exception as exc:
            raise ParseError(
                ErrorCode.INVALID_LATEX,
                "មិនអាចអានទម្រង់ប្រព័ន្ធសមីការនេះបានទេ សូមពិនិត្យការសរសេរឡើងវិញ។",
            ) from exc

        expr = sp.expand(lhs - rhs)
        extra_symbols = expr.free_symbols - {x, y}
        if extra_symbols:
            raise ParseError(
                ErrorCode.UNSUPPORTED_PROBLEM,
                "ប្រព័ន្ធសមីការគាំទ្រតែអញ្ញាត x និង y ប៉ុណ្ណោះ។",
            )

        try:
            poly = sp.Poly(expr, x, y)
        except sp.PolynomialError as exc:
            raise ParseError(
                ErrorCode.UNSUPPORTED_PROBLEM,
                "ប្រព័ន្ធសមីការត្រូវតែជាសមីការដឺក្រេទី១ មានពីរអញ្ញាត x និង y។",
            ) from exc

        if poly.total_degree() > 1:
            raise ParseError(
                ErrorCode.UNSUPPORTED_PROBLEM,
                "ប្រព័ន្ធសមីការគាំទ្រតែសមីការដឺក្រេទី១ (លីនេអ៊ែរ) ប៉ុណ្ណោះ។",
            )

        a = sp.simplify(poly.coeff_monomial(x))
        b = sp.simplify(poly.coeff_monomial(y))
        c = sp.simplify(-poly.coeff_monomial(1))
        raw_eq = f"{sp.latex(lhs)} = {sp.latex(rhs)}"
        needs_rearr = (
            ("(" in eq_str)
            or (y in lhs.free_symbols and x in rhs.free_symbols)
            or (x in rhs.free_symbols)
            or (y in rhs.free_symbols)
            or (len(lhs.free_symbols) == 0)
        )
        parsed_rows.append((a, b, c, raw_eq, needs_rearr))

    (a1, b1, c1, raw_eq1, r1), (a2, b2, c2, raw_eq2, r2) = parsed_rows
    if a1 == 0 and b1 == 0 and a2 == 0 and b2 == 0:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "ប្រព័ន្ធសមីការត្រូវមានយ៉ាងហោចណាស់អញ្ញាត x ឬ y។",
        )

    return ParsedSystemLinear(
        a1=a1,
        b1=b1,
        c1=c1,
        a2=a2,
        b2=b2,
        c2=c2,
        raw_eq1=raw_eq1,
        raw_eq2=raw_eq2,
        needs_rearrangement=(r1 or r2),
        raw_latex=raw_latex,
    )


def _parse_polynomial_expression(cleaned: str, raw_latex: str) -> ParsedPolynomial:
    try:
        expr = parse_latex(cleaned, backend="lark")
    except Exception as exc:
        raise ParseError(
            ErrorCode.INVALID_LATEX,
            "មិនអាចអានទម្រង់កន្សោមពហុធានេះបានទេ សូមពិនិត្យការសរសេរឡើងវិញ។",
        ) from exc

    x, y = sp.symbols("x y")
    extra_symbols = expr.free_symbols - {x, y}
    if extra_symbols:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "កន្សោមពហុធាគាំទ្រតែអញ្ញាត x និង y ប៉ុណ្ណោះ។",
        )

    if not expr.free_symbols:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "សូមបញ្ចូលកន្សោមពហុធាដែលមានអញ្ញាត x ឬ y ឬបញ្ចូលសមីការដែលមានសញ្ញាស្មើ (=)។",
        )

    expanded = sp.expand(expr)
    syms = sorted(expanded.free_symbols, key=lambda s: s.name)
    if not syms:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "សូមបញ្ចូលកន្សោមពហុធាដែលមានអញ្ញាត x ឬ y។",
        )

    try:
        poly = sp.Poly(expanded, *syms)
    except sp.PolynomialError as exc:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "កន្សោមនេះមិនមែនជាពហុធាត្រឹមត្រូវទេ។",
        ) from exc

    if poly.total_degree() < 1:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "ដឺក្រេនៃពហុធាត្រូវតែធំជាង ឬស្មើ ១។",
        )

    mode = "expand" if expr != expanded else "factor"
    return ParsedPolynomial(
        expr=expr,
        expanded=expanded,
        mode=mode,
        raw_latex=raw_latex,
    )


def parse_problem(raw_latex: str) -> ParsedQuadratic | ParsedLinear | ParsedSystemLinear | ParsedPolynomial:
    if not raw_latex or not raw_latex.strip():
        raise ParseError(ErrorCode.INVALID_LATEX, "សូមបញ្ចូលសមីការ ឬកន្សោមជាមុនសិន។")

    cleaned = sanitize_latex(raw_latex)
    if not cleaned:
        raise ParseError(ErrorCode.INVALID_LATEX, "សូមបញ្ចូលសមីការ ឬកន្សោមជាមុនសិន។")

    # 1. System of 2 linear equations (\begin{cases}...\end{cases} or two equations separated by ; or ,)
    env_match = re.search(
        r"\\begin\{(?:cases|matrix|pmatrix|bmatrix|aligned|array)\}(?:\{[^}]*\})?(.*?)\\end\{(?:cases|matrix|pmatrix|bmatrix|aligned|array)\}",
        cleaned,
        flags=re.DOTALL,
    )
    if env_match:
        inner = env_match.group(1)
        eq_strs = [line.strip().rstrip(",;") for line in re.split(r"\\\\", inner) if line.strip()]
        return _parse_system_equations(eq_strs, raw_latex)

    if cleaned.count("=") == 2 and (";" in cleaned or "," in cleaned):
        sep = ";" if ";" in cleaned else ","
        eq_strs = [part.strip() for part in cleaned.split(sep) if part.strip()]
        return _parse_system_equations(eq_strs, raw_latex)

    # 2. Polynomial expression (no '=' sign) -> Expand or Factor
    if "=" not in cleaned:
        return _parse_polynomial_expression(cleaned, raw_latex)

    # 3. Single equation (Linear or Quadratic in x)
    parts = cleaned.split("=")
    if len(parts) > 2:
        raise ParseError(ErrorCode.INVALID_LATEX, "ទម្រង់សមីការមិនត្រឹមត្រូវ (មានសញ្ញាស្មើ '=' ច្រើនជាងមួយ)។")

    lhs_str = parts[0].strip()
    rhs_str = parts[1].strip()

    if not lhs_str or not rhs_str:
        raise ParseError(ErrorCode.INVALID_LATEX, "សមីការខ្វះអង្គម្ខាង នៅមុខ ឬក្រោយសញ្ញាស្មើ '='។")

    try:
        lhs = parse_latex(lhs_str, backend="lark")
        rhs = parse_latex(rhs_str, backend="lark")
    except Exception as exc:
        raise ParseError(
            ErrorCode.INVALID_LATEX,
            "មិនអាចអានទម្រង់គណិតវិទ្យានេះបានទេ សូមពិនិត្យការសរសេរឡើងវិញ។",
        ) from exc

    x = sp.Symbol("x")
    expr = sp.expand(lhs - rhs)
    extra_symbols = expr.free_symbols - {x}
    if extra_symbols:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "សមីការមានអញ្ញាតលើសពី x ។ ប្រសិនបើជាប្រព័ន្ធសមីការ សូមបញ្ចូលសមីការទាំងពីរដោយប្រើសញ្ញា (;)។",
        )

    try:
        poly = sp.Poly(expr, x)
    except sp.PolynomialError as exc:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "បច្ចុប្បន្នគាំទ្រតែសមីការពហុធាដឺក្រេទី១ ដឺក្រេទី២ និងប្រព័ន្ធសមីការដឺក្រេទី១ ប៉ុណ្ណោះ។",
        ) from exc

    deg = poly.degree()

    if deg == 2:
        a = sp.simplify(poly.nth(2))
        b = sp.simplify(poly.nth(1))
        c = sp.simplify(poly.nth(0))
        needs_rearrangement = (rhs_str != "0") or ("(" in cleaned)
        return ParsedQuadratic(
            a=a,
            b=b,
            c=c,
            needs_rearrangement=needs_rearrangement,
            raw=raw_latex,
        )

    if deg == 1:
        return ParsedLinear(
            lhs=lhs,
            rhs=rhs,
            a=sp.simplify(poly.nth(1)),
            b=sp.simplify(poly.nth(0)),
            raw_latex=raw_latex,
        )

    if "x^2" in cleaned or "x^{2}" in cleaned or "x" not in cleaned:
        raise ParseError(
            ErrorCode.UNSUPPORTED_PROBLEM,
            "សមីការនេះមិនមែនជាសមីការដឺក្រេទី១ ឬដឺក្រេទី២ ត្រឹមត្រូវទេ។",
        )

    return ParsedLinear(
        lhs=lhs,
        rhs=rhs,
        a=sp.Integer(0),
        b=sp.simplify(poly.nth(0)),
        raw_latex=raw_latex,
    )