from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_quadratic_delta_positive():
    res = client.post("/api/solve", json={"latex": "2x^2+3x-5=0"})
    assert res.status_code == 200
    data = res.json()
    assert data["problem_type"] == "quadratic_equation"
    assert data["method"] == "delta"
    assert data["final_answer_latex"] == r"x_1 = - \frac{5}{2}, \; x_2 = 1"


def test_quadratic_delta_prime_and_rearrangement():
    res = client.post("/api/solve", json={"latex": "x^2 - 5x + 6 = 0"})
    assert res.status_code == 200
    assert res.json()["final_answer_latex"] == r"x_1 = 2, \; x_2 = 3"

    res2 = client.post("/api/solve", json={"latex": "(x-1)(x+2)=0"})
    assert res2.status_code == 200
    assert len(res2.json()["steps"]) == 3


def test_quadratic_no_real_roots():
    res = client.post("/api/solve", json={"latex": "x^2 + x + 1 = 0"})
    assert res.status_code == 200
    assert res.json()["final_answer_latex"] is None


def test_linear_standard_and_transposition():
    res = client.post("/api/solve", json={"latex": "3x + 5 = 2x - 1"})
    assert res.status_code == 200
    data = res.json()
    assert data["problem_type"] == "linear_equation"
    assert data["method"] == "linear_balance"
    assert data["final_answer_latex"] == "x = -6"


def test_linear_parentheses_and_fraction():
    res = client.post("/api/solve", json={"latex": "2(x - 3) + 4 = 5x - 1"})
    assert res.status_code == 200
    assert res.json()["final_answer_latex"] == r"x = - \frac{1}{3}"


def test_linear_degenerate_cases():
    no_sol = client.post("/api/solve", json={"latex": "2x + 1 = 2x + 5"})
    assert no_sol.status_code == 200
    assert no_sol.json()["final_answer_latex"] is None

    inf_sol = client.post("/api/solve", json={"latex": "2(x + 1) = 2x + 2"})
    assert inf_sol.status_code == 200
    assert inf_sol.json()["final_answer_latex"] == r"x \in \mathbb{R}"


def test_invalid_and_unsupported_inputs():
    bad = client.post("/api/solve", json={"latex": "0x^2 + 3 = 0"})
    assert bad.status_code == 422
    assert bad.json()["error_code"] == "UNSUPPORTED_PROBLEM"


def test_system_substitution_method():
    res = client.post("/api/solve", json={"latex": r"\begin{cases} 2x + y = 5 \\ x - y = 1 \end{cases}"})
    assert res.status_code == 200
    data = res.json()
    assert data["problem_type"] == "linear_system"
    assert data["method"] == "substitution"
    assert data["final_answer_latex"] == r"(x, y) = \left(2, \; 1\right)"


def test_system_elimination_method():
    res = client.post("/api/solve", json={"latex": r"\begin{cases} 2x + 3y = 8 \\ 3x - 2y = -1 \end{cases}"})
    assert res.status_code == 200
    data = res.json()
    assert data["problem_type"] == "linear_system"
    assert data["method"] == "elimination"
    assert data["final_answer_latex"] == r"(x, y) = \left(1, \; 2\right)"


def test_system_semicolon_and_degenerate_cases():
    no_sol = client.post("/api/solve", json={"latex": "x + y = 3; 2x + 2y = 10"})
    assert no_sol.status_code == 200
    assert no_sol.json()["final_answer_latex"] is None

    inf_sol = client.post("/api/solve", json={"latex": "x - 2y = 4, 2x - 4y = 8"})
    assert inf_sol.status_code == 200
    assert inf_sol.json()["final_answer_latex"] is None


def test_polynomial_expand():
    res = client.post("/api/solve", json={"latex": "(2x - 3)^2"})
    assert res.status_code == 200
    data = res.json()
    assert data["problem_type"] == "polynomial"
    assert data["method"] == "expand"
    assert data["final_answer_latex"] == "4 x^{2} - 12 x + 9"

    res2 = client.post("/api/solve", json={"latex": "(x + 2)^2 - (x - 1)(x + 3)"})
    assert res2.status_code == 200
    assert res2.json()["final_answer_latex"] == "2 x + 7"


def test_polynomial_factor():
    res = client.post("/api/solve", json={"latex": "2x^2 - 8"})
    assert res.status_code == 200
    data = res.json()
    assert data["problem_type"] == "polynomial"
    assert data["method"] == "factor"
    assert len(data["steps"]) == 2
    assert data["final_answer_latex"] == r"2\left(x - 2\right) \left(x + 2\right)"

    res2 = client.post("/api/solve", json={"latex": "x^2 - 5x + 6"})
    assert res2.status_code == 200
    assert len(res2.json()["steps"]) == 2