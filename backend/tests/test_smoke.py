import sympy as sp


def test_sympy_environment():
    x = sp.Symbol("x")
    assert sp.limit(sp.tan(x) / x, x, 0) == 1
