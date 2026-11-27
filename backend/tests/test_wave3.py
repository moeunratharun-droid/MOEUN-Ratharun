import re
from fastapi.testclient import TestClient
from app.main import app
from app.solvers.wave3_router import try_solve_wave3

client = TestClient(app)
RAW_BACKSLASH_RE = re.compile(r"\\(frac|pi|sqrt|cdot|left|right|tan|sin|cos|Delta|lim|to|infty|le|ge|neq)\b")


def test_limit_pi_half_tan_indeterminate_0_times_inf() -> None:
    res = try_solve_wave3(r"\lim_{x \to \frac{\pi}{2}} (\pi^2 - 4x^2)\tan x")
    assert res is not None
    assert res["problem_type"] == "limit"
    assert res["method"] == "limit_indeterminate_factor"
    assert res["final_answer_latex"].endswith(r"= 4 \pi")
    # Must name the 0 * oo indeterminate form before transforming
    assert any(r"0 \cdot \infty" in s["exam_text_km"] for s in res["steps"])
    # No text segment may ever contain a raw LaTeX backslash command
    for step in res["steps"]:
        for seg in step["exam_text_segments"] + step["explanation_segments"] + step["rubric_tip_segments"]:
            if seg["type"] == "text":
                assert not RAW_BACKSLASH_RE.search(seg["value"]), f"Raw LaTeX in text segment: {seg}"


def test_limit_additional_indeterminate_forms() -> None:
    res_x_lnx = try_solve_wave3(r"\lim_{x \to 0^+} x \ln(x)")
    assert res_x_lnx is not None
    assert res_x_lnx["final_answer_latex"].endswith("= 0")

    res_e = try_solve_wave3(r"\lim_{x \to +\infty} \left(1 + \frac{1}{x}\right)^x")
    assert res_e is not None
    assert res_e["final_answer_latex"].endswith("= e")


def test_all_solvers_emit_clean_rich_segments_and_no_double_equals() -> None:
    samples = [
        r"2x - 6 = 0",
        r"x^2 - 5x + 6 = 0",
        r"\begin{cases} x + y = 5 \\ x - y = 1 \end{cases}",
        r"(x + 2)^2 - 4",
        r"\lim_{x \to \frac{\pi}{2}} (\pi^2 - 4x^2)\tan x",
        r"\lim_{x \to 2} (x - 2)",
    ]
    for latex in samples:
        resp = client.post("/api/solve", json={"latex": latex})
        assert resp.status_code == 200, f"Failed on {latex}: {resp.text}"
        data = resp.json()
        for seg in data["opening_segments"] + data["conclusion_segments"]:
            if seg["type"] == "text":
                assert not RAW_BACKSLASH_RE.search(seg["value"])
        for step in data["steps"]:
            if step.get("math_latex"):
                assert "= 0 = 0" not in step["math_latex"]
            for seg in (
                step["exam_text_segments"]
                + step["explanation_segments"]
                + step["rubric_tip_segments"]
            ):
                if seg["type"] == "text":
                    assert not RAW_BACKSLASH_RE.search(seg["value"])