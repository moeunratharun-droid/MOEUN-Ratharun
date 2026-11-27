import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.mark.parametrize(
    "latex, expected_final, expected_excluded, expected_verdicts",
    [
        # 1. Linear over linear (1 valid fractional root)
        (r"\frac{x+1}{x-2}=3", r"x = \frac{7}{2}", ["2"], [("យក",)]),
        # 2. Linear extraneous root -> empty set
        (r"\frac{x}{x-1}=\frac{1}{x-1}", r"S = \varnothing", ["1"], [("មិនយក",)]),
        # 3. Sum of fractions -> linear valid
        (r"\frac{1}{x-1}+\frac{1}{x+1}=\frac{4}{x^2-1}", r"x = 2", ["-1", "1"], [("យក",)]),
        # 4. Sum of fractions -> extraneous root
        (r"\frac{1}{x-1}+\frac{1}{x+1}=\frac{2}{x^2-1}", r"S = \varnothing", ["-1", "1"], [("មិនយក",)]),
        # 5. Cross-multiplication linear valid
        (r"\frac{x+2}{x-1}=\frac{x+6}{x+1}", r"x = 4", ["-1", "1"], [("យក",)]),
        # 6. Quadratic with 2 valid roots
        (r"\frac{x}{x-2}+\frac{2}{x+1}=2", r"x_1 = 0, \; x_2 = 5", ["-1", "2"], [("យក", "យក")]),
        # 7. Quadratic with 1 valid, 1 extraneous
        (r"\frac{x^2}{x-2}=\frac{4}{x-2}", r"x = -2", ["2"], [("យក", "មិនយក")]),
        # 8. Quadratic with delta' < 0 (no real roots)
        (r"\frac{x^2+3}{x-1}=4", r"S = \varnothing", ["1"], [()]),
        # 9. Quadratic with delta' > 0 (2 integer roots)
        (r"\frac{x^2-5}{x-2}=4", r"x_1 = 1, \; x_2 = 3", ["2"], [("យក", "យក")]),
        # 10. Quadratic double root accepted
        (r"\frac{x^2}{x-1}=4", r"x = 2", ["1"], [("យក",)]),
        # 11. Quadratic double root rejected
        (r"\frac{x^2-2x+1}{x-1}=0", r"S = \varnothing", ["1"], [("មិនយក",)]),
        # 12. Negative fractional root
        (r"\frac{2x+5}{x-1}=-1", r"x = - \frac{4}{3}", ["1"], [("យក",)]),
        # 13. Numeric + variable denominators
        (r"\frac{1}{x}+\frac{1}{2}=\frac{3}{2x}", r"x = 1", ["0"], [("យក",)]),
        # 14. Denominator always nonzero in R
        (r"\frac{x+3}{x^2+1}=1", r"x_1 = -1, \; x_2 = 2", [], [("យក", "យក")]),
        # 15. Reciprocal sum (2 valid roots)
        (r"x+\frac{1}{x}=\frac{5}{2}", r"x_1 = \frac{1}{2}, \; x_2 = 2", ["0"], [("យក", "យក")]),
        # 16. Reciprocal sum no real roots
        (r"x+\frac{1}{x}=1", r"S = \varnothing", ["0"], [()]),
        # 17. Cross-mult integer valid
        (r"\frac{x+3}{x-2}=\frac{x-1}{x-4}", r"x = 7", ["2", "4"], [("យក",)]),
        # 18. Three-term rational extraneous
        (r"\frac{2}{x-2}-\frac{1}{x+2}=\frac{4}{x^2-4}", r"S = \varnothing", ["-2", "2"], [("មិនយក",)]),
        # 19. Three-term rational valid
        (r"\frac{3}{x-1}-\frac{2}{x+1}=\frac{8}{x^2-1}", r"x = 3", ["-1", "1"], [("យក",)]),
        # 20. Factorable numerator with 1 valid, 1 rejected
        (r"\frac{x^2-9}{x+3}=0", r"x = 3", ["-3"], [("មិនយក", "យក")]),
    ],
)
def test_wave2_rational_equations(latex, expected_final, expected_excluded, expected_verdicts):
    res = client.post("/api/solve", json={"latex": latex})
    assert res.status_code == 200
    data = res.json()
    assert data["problem_type"] == "rational_equation"
    assert data["final_answer_latex"] == expected_final
    assert data["excluded_values_latex"] == expected_excluded
    assert any("លក្ខខណ្ឌកំណត់" in s["latex"] for s in data["steps"])
    verdicts = tuple(v["verdict"] for v in data.get("root_verdicts", []))
    assert verdicts == expected_verdicts[0]


@pytest.mark.parametrize(
    "latex, expected_final, expected_intervals",
    [
        # 1-4: a > 0, delta > 0
        (r"x^2-5x+6>0", r"S = (-\infty, 2) \cup (3, +\infty)", ["+", "-", "+"]),
        (r"x^2-5x+6 \ge 0", r"S = (-\infty, 2] \cup [3, +\infty)", ["+", "-", "+"]),
        (r"x^2-5x+6<0", r"S = (2, 3)", ["+", "-", "+"]),
        (r"x^2-5x+6 \le 0", r"S = [2, 3]", ["+", "-", "+"]),
        # 5-8: a < 0, delta > 0
        (r"-x^2+3x-2>0", r"S = (1, 2)", ["-", "+", "-"]),
        (r"-x^2+3x-2 \ge 0", r"S = [1, 2]", ["-", "+", "-"]),
        (r"-x^2+3x-2<0", r"S = (-\infty, 1) \cup (2, +\infty)", ["-", "+", "-"]),
        (r"-x^2+3x-2 \le 0", r"S = (-\infty, 1] \cup [2, +\infty)", ["-", "+", "-"]),
        # 9-12: a > 0, delta' = 0
        (r"x^2-4x+4>0", r"S = \mathbb{R} \setminus \{2\}", ["+", "+"]),
        (r"x^2-4x+4 \ge 0", r"S = \mathbb{R}", ["+", "+"]),
        (r"x^2-4x+4<0", r"S = \varnothing", ["+", "+"]),
        (r"x^2-4x+4 \le 0", r"S = \{2\}", ["+", "+"]),
        # 13-16: a < 0, delta' = 0
        (r"-x^2+2x-1>0", r"S = \varnothing", ["-", "-"]),
        (r"-x^2+2x-1 \ge 0", r"S = \{1\}", ["-", "-"]),
        (r"-x^2+2x-1<0", r"S = \mathbb{R} \setminus \{1\}", ["-", "-"]),
        (r"-x^2+2x-1 \le 0", r"S = \mathbb{R}", ["-", "-"]),
        # 17-19: delta' < 0
        (r"x^2+2x+5>0", r"S = \mathbb{R}", ["+"]),
        (r"x^2+2x+5 \le 0", r"S = \varnothing", ["+"]),
        (r"-x^2-4x-5<0", r"S = \mathbb{R}", ["-"]),
        # 20: Rearrangement + fractional root
        (r"2x^2+3x \ge 5", r"S = (-\infty, - \frac{5}{2}] \cup [1, +\infty)", ["+", "-", "+"]),
    ],
)
def test_wave2_quadratic_inequalities(latex, expected_final, expected_intervals):
    res = client.post("/api/solve", json={"latex": latex})
    assert res.status_code == 200
    data = res.json()
    assert data["problem_type"] == "quadratic_inequality"
    assert data["final_answer_latex"] == expected_final
    assert data["sign_table"]["intervals"] == expected_intervals