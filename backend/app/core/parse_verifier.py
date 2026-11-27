from __future__ import annotations

import cmath
import random
import re
import string
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import sympy as sp
from sympy.parsing.latex import parse_latex
from sympy.parsing.sympy_parser import (
    auto_number,
    convert_xor,
    parse_expr,
    standard_transformations,
)

BLOCKED_MESSAGE_KM = "មិនអាចយល់លំហាត់នេះបានច្បាស់ សូមពិនិត្យការវាយ"

KNOWN_FUNCTIONS = (
    "arcsin", "arccos", "arctan",
    "asin", "acos", "atan",
    "sinh", "cosh", "tanh",
    "sin", "cos", "tan", "cot", "sec", "csc",
    "ln", "log", "exp", "sqrt", "abs",
)

FUNC_TO_SYMPY_NAMES: Dict[str, Set[str]] = {
    "sin": {"sin"},
    "cos": {"cos"},
    "tan": {"tan"},
    "cot": {"cot"},
    "sec": {"sec"},
    "csc": {"csc"},
    "arcsin": {"asin"},
    "arccos": {"acos"},
    "arctan": {"atan"},
    "asin": {"asin"},
    "acos": {"acos"},
    "atan": {"atan"},
    "sinh": {"sinh"},
    "cosh": {"cosh"},
    "tanh": {"tanh"},
    "ln": {"log"},
    "log": {"log"},
    "exp": {"exp"},
    "abs": {"Abs"},
}

LOCAL_DICT: Dict[str, object] = {
    **{ch: sp.Symbol(ch) for ch in string.ascii_lowercase},
    "pi": sp.pi,
    "oo": sp.oo,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
    "sec": sp.sec,
    "csc": sp.csc,
    "arcsin": sp.asin,
    "arccos": sp.acos,
    "arctan": sp.atan,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "tanh": sp.tanh,
    "ln": sp.log,
    "log": sp.log,
    "exp": sp.exp,
    "sqrt": sp.sqrt,
    "abs": sp.Abs,
}


class ParseVerificationError(ValueError):
    """Raised when dual-parse verification blocks an ambiguous or dropped parse."""

    def __init__(
        self,
        reason: str,
        raw_latex: str,
        understood_latex: str = "",
        missing_tokens: Optional[List[str]] = None,
    ) -> None:
        super().__init__(reason)
        self.message_km = BLOCKED_MESSAGE_KM
        self.reason = reason
        self.raw_latex = raw_latex
        self.understood_latex = understood_latex
        self.missing_tokens = missing_tokens or []

    def to_payload(self) -> Dict[str, object]:
        return {
            "status": "blocked",
            "error_code": "PARSE_VERIFICATION_FAILED",
            "message_km": self.message_km,
            "raw_input_latex": self.raw_latex,
            "understood_latex": self.understood_latex,
            "reason": self.reason,
            "missing_tokens": self.missing_tokens,
        }


@dataclass
class VerifiedParseResult:
    expr: sp.Expr
    raw_latex: str
    understood_latex: str
    route_a_expr: sp.Expr
    route_b_expr: sp.Expr
    checked_points: int
    detected_tokens: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Normalization helpers (shared lightly, keeping Route A & Route B distinct)
# ---------------------------------------------------------------------------

def _normalize_unicode_and_mathlive(latex: str) -> str:
    s = latex.strip()
    replacements = {
        "−": "-",
        "–": "-",
        "—": "-",
        "·": r"\cdot ",
        "×": r"\times ",
        "÷": "/",
        "π": r"\pi ",
        "∞": r"\infty ",
        "²": "^2",
        "³": "^3",
        r"\,": " ",
        r"\;": " ",
        r"\:": " ",
        r"\!": "",
        r"\quad": " ",
        r"\qquad": " ",
        r"\left": "",
        r"\right": "",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)

    # MathLive often emits \operatorname{tan}, \mathrm{sin}, etc.
    s = re.sub(
        r"\\(?:operatorname|mathrm|text)\s*\{([a-zA-Z]+)\}",
        lambda m: f"\\{m.group(1)}" if m.group(1) in KNOWN_FUNCTIONS else m.group(1),
        s,
    )
    # Remove empty MathLive placeholders if any
    s = s.replace(r"\placeholder{}", "")
    return s.strip()


def _extract_braced(s: str, start: int) -> Tuple[str, int]:
    """Given s[start] == '{', return (inner_content, index_after_closing_brace)."""
    if start >= len(s) or s[start] != "{":
        raise ValueError(f"Expected '{{' at index {start} in {s!r}")
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return s[start + 1 : i], i + 1
    raise ValueError(f"Unmatched '{{' in {s!r}")


def _skip_ws(s: str, idx: int) -> int:
    while idx < len(s) and s[idx].isspace():
        idx += 1
    return idx


def _replace_frac(s: str) -> str:
    for _ in range(50):
        m = re.search(r"\\(?:d|t)?frac\b", s)
        if not m:
            break
        i = _skip_ws(s, m.end())
        num, i = _extract_braced(s, i)
        i = _skip_ws(s, i)
        den, i = _extract_braced(s, i)
        s = f"{s[:m.start()]}(({num})/({den})){s[i:]}"
    return s


def _replace_sqrt(s: str) -> str:
    for _ in range(50):
        m = re.search(r"\\sqrt\b", s)
        if not m:
            break
        i = _skip_ws(s, m.end())
        root_deg: Optional[str] = None
        if i < len(s) and s[i] == "[":
            close = s.find("]", i)
            if close == -1:
                raise ValueError(f"Unmatched '[' in \\sqrt in {s!r}")
            root_deg = s[i + 1 : close]
            i = _skip_ws(s, close + 1)
        arg, i = _extract_braced(s, i)
        replacement = f"({arg})**(1/({root_deg}))" if root_deg else f"sqrt({arg})"
        s = f"{s[:m.start()]}{replacement}{s[i:]}"
    return s


def _replace_braced_powers(s: str) -> str:
    for _ in range(100):
        idx = s.find("^{")
        if idx == -1:
            break
        inner, end = _extract_braced(s, idx + 1)
        s = f"{s[:idx]}**({inner}){s[end:]}"
    s = re.sub(r"\^([a-zA-Z0-9])", r"**\1", s)
    return s


# ---------------------------------------------------------------------------
# Route A: SymPy parse_latex
# ---------------------------------------------------------------------------

def _parse_route_a(raw_latex: str) -> sp.Expr:
    s = _normalize_unicode_and_mathlive(raw_latex)
    # Ensure bare function names like tan(x) have a backslash for parse_latex
    fn_alt = "|".join(sorted(KNOWN_FUNCTIONS, key=len, reverse=True))
    s = re.sub(rf"(?<!\\)\b({fn_alt})(?=\s*[\(\s])", r"\\\1", s)
    # Prevent parse_latex from treating x(x+1) as an undefined function f(x)
    s = re.sub(r"(?<![a-zA-Z\\])([a-zA-Z])\s*\(", r"\1*(", s)
    expr = parse_latex(s)
    return expr.subs(sp.Symbol("pi"), sp.pi)


# ---------------------------------------------------------------------------
# Route B: Independent custom LaTeX -> SymPy expression parser
# ---------------------------------------------------------------------------

_FUNC_PATTERN = "|".join(sorted(KNOWN_FUNCTIONS, key=len, reverse=True))
_TOKEN_RE = re.compile(
    rf"""
    (?P<NUMBER>\d+(?:\.\d+)?)
    | (?P<FUNC>\b(?:{_FUNC_PATTERN})\b)
    | (?P<CONST>\b(?:pi|oo)\b)
    | (?P<IDENT>[a-zA-Z])
    | (?P<POW>\*\*)
    | (?P<OP>[+\-*/])
    | (?P<LPAREN>\()
    | (?P<RPAREN>\))
    | (?P<WS>\s+)
    | (?P<OTHER>.)
    """,
    re.VERBOSE,
)


def _insert_implicit_multiplication(expr_str: str) -> str:
    tokens: List[Tuple[str, str]] = []
    for m in _TOKEN_RE.finditer(expr_str):
        kind = m.lastgroup
        if kind == "WS":
            continue
        if kind == "OTHER":
            raise ValueError(f"Unsupported token {m.group()!r} in {expr_str!r}")
        tokens.append((kind or "", m.group()))

    out: List[str] = []
    left_mul = {"NUMBER", "IDENT", "CONST", "RPAREN"}
    right_mul = {"NUMBER", "IDENT", "CONST", "FUNC", "LPAREN"}

    for idx, (kind, val) in enumerate(tokens):
        if idx > 0:
            prev_kind = tokens[idx - 1][0]
            if prev_kind in left_mul and kind in right_mul:
                out.append("*")
        out.append(val)
    return "".join(out)


def _parse_route_b(raw_latex: str) -> sp.Expr:
    s = _normalize_unicode_and_mathlive(raw_latex)
    s = s.replace(r"\cdot", "*").replace(r"\times", "*")
    s = _replace_frac(s)
    s = _replace_sqrt(s)

    # Convert trig/log powers: \sin^2(x) or \sin^{2} x -> (\sin(x))^2
    s = re.sub(
        rf"\\({_FUNC_PATTERN})\s*\^(\{{[^{{}}]+\}}|[0-9]+)\s*\(([^()]+)\)",
        r"(\\\1(\3))^\2",
        s,
    )
    s = re.sub(
        rf"\\({_FUNC_PATTERN})\s*\^(\{{[^{{}}]+\}}|[0-9]+)\s+((?:\\pi|[a-zA-Z0-9]+))",
        r"(\\\1(\3))^\2",
        s,
    )

    # Wrap bare function arguments without parens: \sin x -> \sin(x)
    s = re.sub(
        rf"\\({_FUNC_PATTERN})\s+(?![(\[])((?:\\pi|[a-zA-Z0-9]+)(?:\^(?:\{{[^{{}}]+\}}|[a-zA-Z0-9]))?)",
        r"\\\1(\2)",
        s,
    )

    # Constants as parenthesized tokens so boundaries like 2\pi x become 2*(pi)*x
    s = re.sub(r"\\pi\b", " (pi) ", s)
    s = re.sub(r"\\infty\b", " (oo) ", s)

    # Strip backslashes on known functions (keep leading space to separate from preceding variable)
    s = re.sub(rf"\\({_FUNC_PATTERN})\b", r" \1", s)

    # Convert powers and insert explicit '*'
    s = _replace_braced_powers(s)
    s = s.replace("{", "(").replace("}", ")")
    s = _insert_implicit_multiplication(s)

    return parse_expr(
        s,
        local_dict=LOCAL_DICT,
        transformations=standard_transformations + (auto_number, convert_xor),
        evaluate=True,
    )


# ---------------------------------------------------------------------------
# Token / Function audit & Numerical Equivalence Check
# ---------------------------------------------------------------------------

def _extract_input_tokens(raw_latex: str) -> Set[str]:
    s = _normalize_unicode_and_mathlive(raw_latex)
    found: Set[str] = set()
    for fn in KNOWN_FUNCTIONS:
        if re.search(rf"(?:\\|\b){fn}\b", s):
            found.add(fn)
    if re.search(r"\\(?:d|t)?frac\b", s):
        found.add("frac")
    if re.search(r"\\lim\b", s):
        found.add("lim")
    return found


def _audit_tokens_in_expr(
    tokens: Set[str], expr: sp.Expr, is_limit_context: bool = False
) -> List[str]:
    missing: List[str] = []
    present_func_names = {f.func.__name__ for f in expr.atoms(sp.Function)}

    for tok in sorted(tokens):
        if tok == "lim":
            if not is_limit_context and not expr.atoms(sp.Limit):
                missing.append("lim")
        elif tok == "sqrt":
            has_root = any(
                isinstance(p.exp, sp.Rational) and p.exp.q >= 2
                for p in expr.atoms(sp.Pow)
            )
            if not has_root:
                missing.append("sqrt")
        elif tok == "frac":
            _, denom = sp.fraction(expr)
            has_rational_coeff = any(
                isinstance(r, sp.Rational) and r.q != 1
                for r in expr.atoms(sp.Rational)
            )
            has_neg_pow = any(
                p.exp.is_number and p.exp.is_real and bool(p.exp < 0)
                for p in expr.atoms(sp.Pow)
            )
            if denom == 1 and not has_rational_coeff and not has_neg_pow:
                missing.append("frac")
        else:
            expected_names = FUNC_TO_SYMPY_NAMES.get(tok, {tok})
            if not (present_func_names & expected_names):
                missing.append(tok)
    return missing


def _numerically_equivalent(
    expr_a: sp.Expr,
    expr_b: sp.Expr,
    min_valid_points: int = 5,
    target_points: int = 7,
    tol: float = 1e-6,
) -> Tuple[bool, int]:
    symbols = sorted(expr_a.free_symbols | expr_b.free_symbols, key=lambda s: s.name)

    if not symbols:
        try:
            va = complex(expr_a.evalf(30))
            vb = complex(expr_b.evalf(30))
        except Exception:
            return False, 0
        if not (cmath.isfinite(va) and cmath.isfinite(vb)):
            return False, 0
        ok = abs(va - vb) <= max(tol, tol * max(abs(va), abs(vb)))
        return ok, 1

    rng = random.Random(20261127)
    valid = 0
    for _ in range(60):
        if valid >= target_points:
            break
        subs = {}
        for sym in symbols:
            # Stay away from 0, ±pi/2, and integers to avoid common poles
            val = rng.uniform(0.35, 1.25) * rng.choice([-1.0, 1.0]) + rng.uniform(0.05, 0.15)
            subs[sym] = val
        try:
            va = complex(expr_a.evalf(30, subs=subs))
            vb = complex(expr_b.evalf(30, subs=subs))
        except Exception:
            continue
        if not (cmath.isfinite(va) and cmath.isfinite(vb)):
            continue
        valid += 1
        if abs(va - vb) > max(tol, tol * max(abs(va), abs(vb))):
            return False, valid

    return valid >= min_valid_points, valid


# ---------------------------------------------------------------------------
# Public API for all solvers
# ---------------------------------------------------------------------------

def verify_and_parse(
    raw_latex: str, *, is_limit_context: bool = False
) -> VerifiedParseResult:
    """Parse with two independent routes, verify numerically + structurally, or block."""
    tokens = _extract_input_tokens(raw_latex)

    err_a: Optional[Exception] = None
    err_b: Optional[Exception] = None
    expr_a: Optional[sp.Expr] = None
    expr_b: Optional[sp.Expr] = None

    try:
        expr_a = _parse_route_a(raw_latex)
    except Exception as exc:
        err_a = exc

    try:
        expr_b = _parse_route_b(raw_latex)
    except Exception as exc:
        err_b = exc

    understood = (
        sp.latex(expr_a)
        if expr_a is not None
        else (sp.latex(expr_b) if expr_b is not None else "")
    )

    if expr_a is None or expr_b is None:
        raise ParseVerificationError(
            reason=f"Dual-parse failure (route_a={err_a}, route_b={err_b})",
            raw_latex=raw_latex,
            understood_latex=understood,
        )

    # Check function/operator token survival on both routes
    missing_a = _audit_tokens_in_expr(tokens, expr_a, is_limit_context=is_limit_context)
    missing_b = _audit_tokens_in_expr(tokens, expr_b, is_limit_context=is_limit_context)
    if missing_a or missing_b:
        missing_all = sorted(set(missing_a) | set(missing_b))
        raise ParseVerificationError(
            reason=f"Dropped function/operator token(s): {missing_all}",
            raw_latex=raw_latex,
            understood_latex=sp.latex(expr_a),
            missing_tokens=missing_all,
        )

    # Check distinct function counts match across routes
    funcs_a = {f.func for f in expr_a.atoms(sp.Function)}
    funcs_b = {f.func for f in expr_b.atoms(sp.Function)}
    if funcs_a != funcs_b:
        raise ParseVerificationError(
            reason=f"Distinct functions mismatch: route_a={funcs_a} vs route_b={funcs_b}",
            raw_latex=raw_latex,
            understood_latex=sp.latex(expr_a),
        )

    # Numerical check across >= 5 random points
    equiv, checked = _numerically_equivalent(expr_a, expr_b, min_valid_points=5)
    if not equiv:
        raise ParseVerificationError(
            reason=f"Route A ({sp.latex(expr_a)}) != Route B ({sp.latex(expr_b)}) numerically",
            raw_latex=raw_latex,
            understood_latex=sp.latex(expr_a),
        )

    return VerifiedParseResult(
        expr=expr_b,
        raw_latex=raw_latex,
        understood_latex=sp.latex(expr_b),
        route_a_expr=expr_a,
        route_b_expr=expr_b,
        checked_points=checked,
        detected_tokens=sorted(tokens),
    )


def parse_verified_limit(raw_latex: str) -> Tuple[sp.Symbol, sp.Expr, str, VerifiedParseResult]:
    r"""Extract \lim_{var \to point} body without truncating trailing factors, and verify both point and body."""
    s = _normalize_unicode_and_mathlive(raw_latex)
    m = re.search(r"\\lim\s*(?:\\limits\s*)?_", s)
    if not m:
        raise ParseVerificationError("Not a valid \\lim expression", raw_latex=raw_latex)

    sub, after_sub = _extract_braced(s, _skip_ws(s, m.end()))
    body_latex = s[after_sub:].strip()
    if not body_latex:
        raise ParseVerificationError("Empty limit body", raw_latex=raw_latex)

    arrow = re.split(r"\\to|\\rightarrow|->", sub, maxsplit=1)
    if len(arrow) != 2:
        raise ParseVerificationError("Missing arrow in limit subscript", raw_latex=raw_latex)

    var_name = arrow[0].strip()
    point_raw = arrow[1].strip()
    direction = "+-"
    if point_raw.endswith("^{+}") or point_raw.endswith("^+"):
        direction = "+"
        point_raw = re.sub(r"\^\{\+\}|\^\+$", "", point_raw).strip()
    elif point_raw.endswith("^{-}") or point_raw.endswith("^-"):
        direction = "-"
        point_raw = re.sub(r"\^\{\-\}|\^\-$", "", point_raw).strip()

    point_compact = point_raw.replace(" ", "").strip("{}")
    if point_compact in (r"\infty", r"+\infty", "oo", "+oo"):
        point_expr: sp.Expr = sp.oo
    elif point_compact in (r"-\infty", "-oo"):
        point_expr = -sp.oo
    else:
        point_expr = verify_and_parse(point_raw, is_limit_context=True).expr

    body_res = verify_and_parse(body_latex, is_limit_context=True)
    var = sp.Symbol(var_name)
    return var, point_expr, direction, body_res