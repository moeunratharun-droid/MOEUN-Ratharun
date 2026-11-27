import pytest
import sympy as sp

from app.core.parse_verifier import (
    BLOCKED_MESSAGE_KM,
    ParseVerificationError,
    parse_verified_limit,
    verify_and_parse,
)

x, a, b = sp.symbols("x a b")


def test_critical_limit_preserves_tan_and_equals_4pi():
    raw = r"\lim_{x \to \frac{\pi}{2}} \left(\pi^2 - 4x^2\right)\tan\left(x\right)"
    var, point, direction, body = parse_verified_limit(raw)

    assert var == x
    assert sp.simplify(point - sp.pi / 2) == 0
    assert sp.simplify(body.expr - (sp.pi**2 - 4 * x**2) * sp.tan(x)) == 0
    assert sp.tan in {f.func for f in body.expr.atoms(sp.Function)}

    result = sp.limit(body.expr, var, point)
    assert sp.simplify(result - 4 * sp.pi) == 0


@pytest.mark.parametrize(
    "raw_latex, expected",
    [
        (r"2x", 2 * x),
        (r"(x-1)(x+2)", (x - 1) * (x + 2)),
        (r"(a)(b)tan(x)", a * b * sp.tan(x)),
        (r"3\sin x\cos x", 3 * sp.sin(x) * sp.cos(x)),
        (r"\frac{1}{2}x^2", sp.Rational(1, 2) * x**2),
        (r"x(x+1)", x * (x + 1)),
        (r"\sqrt{2}x", sp.sqrt(2) * x),
        (r"2\pi x", 2 * sp.pi * x),
        (r"(x+1)^2(x-1)", (x + 1) ** 2 * (x - 1)),
        (r"\sin(x)\cos(x)", sp.sin(x) * sp.cos(x)),
    ],
)
def test_implicit_multiplication_exact_match(raw_latex, expected):
    parsed = verify_and_parse(raw_latex)
    assert sp.simplify(parsed.expr - expected) == 0
    assert sp.simplify(parsed.route_a_expr - expected) == 0
    assert sp.simplify(parsed.route_b_expr - expected) == 0
    assert parsed.checked_points >= 5


def test_dropped_function_blocks_with_khmer_message(monkeypatch):
    # Simulate Route A silently dropping \tan(x)
    monkeypatch.setattr(
        "app.core.parse_verifier._parse_route_a",
        lambda _raw: sp.pi**2 - 4 * x**2,
    )
    with pytest.raises(ParseVerificationError) as exc_info:
        verify_and_parse(r"\left(\pi^2 - 4x^2\right)\tan\left(x\right)")

    payload = exc_info.value.to_payload()
    assert payload["message_km"] == BLOCKED_MESSAGE_KM
    assert "tan" in payload["missing_tokens"]
    assert payload["raw_input_latex"]
    assert payload["understood_latex"]