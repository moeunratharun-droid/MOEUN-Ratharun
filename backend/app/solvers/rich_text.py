from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger("khmer_math.rich_text")

_DELIMITED_MATH_RE = re.compile(r"(\$\$?.+?\$\$?|\\\(.+?\\\))", re.DOTALL)
_KHMER_RUN_RE = re.compile(r"([\u1780-\u17FF\u19E0-\u19FF៖។ៗ«»\s]+)")
_KHMER_CHAR_RE = re.compile(r"[\u1780-\u17FF\u19E0-\u19FF]")

# Matches double backslashes before a LaTeX command (e.g. \\frac, \\lim, \\tan)
# while ignoring legitimate row breaks (\\) inside \begin{cases}...\end{cases}
_DOUBLE_SLASH_CMD_RE = re.compile(r"\\\\(?=[a-zA-Z])")

_PLAIN_TEXT_WORDS = {
    "MoEYS",
    "BacII",
    "OCR",
    "LaTeX",
    "KaTeX",
    "JPG",
    "PNG",
    "WEBP",
    "MB",
    "Mouse",
    "Crop",
    "Box",
    "Camera",
    "Upload",
}

_MATH_INDICATOR_RE = re.compile(
    r"(\\[a-zA-Z]+|[=^_<>≠≤≥±·×÷→∞]|"
    r"\b[fghPQ]\s*'?\s*\([a-zA-Z]\)|"
    r"(?<![a-zA-Z])[xyztuvnkmabc](?![a-zA-Z])|"
    r"\d+\s*[+\-*/^=<>]\s*[\da-zA-Z\\(])"
)

_RAW_BACKSLASH_CMD_RE = re.compile(
    r"(\\[a-zA-Z]+(?:_\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}|\^\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}|\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})*)"
)


def txt(value: str) -> dict[str, str]:
    """Create a Khmer/plain text segment."""
    return {"type": "text", "value": value}


def math_seg(latex: str, *, context: str = "solver") -> dict[str, str]:
    """Create a KaTeX math segment from a single-backslash raw LaTeX string."""
    cleaned = sanitize_math_latex(latex, context=context)
    return {"type": "math", "value": cleaned}


def seg_line(*parts: str | dict[str, str], context: str = "solver") -> list[dict[str, str]]:
    """Build a list of RichSegments directly from strings (text) and math_seg(...) dicts."""
    raw: list[dict[str, str]] = []
    for part in parts:
        if isinstance(part, dict):
            if part.get("type") == "math":
                raw.extend(_split_khmer_out_of_math(part.get("value", ""), context=context))
            elif part.get("value"):
                raw.append({"type": "text", "value": part["value"]})
        elif isinstance(part, str) and part:
            if "\\" in part or "$" in part:
                logger.warning(
                    "[RichText:%s] Plain text part contained LaTeX syntax; auto-splitting: %r",
                    context,
                    part,
                )
                raw.extend(to_rich_segments(part, context=context))
            else:
                raw.append({"type": "text", "value": part})
    return _merge_adjacent(_final_backslash_guard(raw, context=context))


def segments_to_plain_text(segments: list[dict[str, str]]) -> str:
    """Derive plain fallback string from structured segments."""
    return "".join(seg["value"] for seg in segments)


def sanitize_math_latex(latex: str, *, context: str = "unknown") -> str:
    """Safety-net sanitizer for math strings; logs a warning whenever it modifies input."""
    original = latex
    s = latex.strip()

    if (s.startswith("$$") and s.endswith("$$") and len(s) > 4) or (
        s.startswith("$") and s.endswith("$") and len(s) > 2
    ):
        s = s.strip("$").strip()
    if s.startswith(r"\(") and s.endswith(r"\)"):
        s = s[2:-2].strip()

    if _DOUBLE_SLASH_CMD_RE.search(s):
        s = _DOUBLE_SLASH_CMD_RE.sub(r"\\", s)

    if s != original.strip():
        logger.warning(
            "[RichText:%s] Sanitized malformed math LaTeX: %r -> %r",
            context,
            original,
            s,
        )
    return s


def _split_khmer_out_of_math(latex: str, *, context: str) -> list[dict[str, str]]:
    """Ensure Khmer characters never enter KaTeX math segments."""
    sanitized = sanitize_math_latex(latex, context=context)
    if not sanitized:
        return []
    if not _KHMER_CHAR_RE.search(sanitized):
        return [{"type": "math", "value": sanitized}]

    logger.warning(
        "[RichText:%s] Khmer characters found inside math segment; splitting: %r",
        context,
        sanitized,
    )
    out: list[dict[str, str]] = []
    for chunk in _KHMER_RUN_RE.split(sanitized):
        if not chunk:
            continue
        if _KHMER_CHAR_RE.search(chunk):
            out.append({"type": "text", "value": chunk})
        elif chunk.strip():
            out.append({"type": "math", "value": chunk.strip()})
    return out


def _is_math_chunk(chunk: str) -> bool:
    stripped = chunk.strip()
    if not stripped:
        return False
    if all(ch in "()[]{}.,;:!?\"'“”–—- " for ch in stripped):
        return False
    words = re.findall(r"[A-Za-z]+", stripped)
    if words and all(w in _PLAIN_TEXT_WORDS for w in words) and "\\" not in stripped:
        if not re.search(r"[=^_<>≠≤≥±·×÷→∞0-9]", stripped):
            return False
    return bool(_MATH_INDICATOR_RE.search(stripped))


def _final_backslash_guard(
    segments: list[dict[str, str]], *, context: str
) -> list[dict[str, str]]:
    guarded: list[dict[str, str]] = []
    for seg in segments:
        if seg["type"] != "text" or "\\" not in seg["value"]:
            guarded.append(seg)
            continue
        logger.warning(
            "[RichText:%s] Raw backslash command escaped into text segment: %r",
            context,
            seg["value"],
        )
        parts = _RAW_BACKSLASH_CMD_RE.split(seg["value"])
        for part in parts:
            if not part:
                continue
            if _RAW_BACKSLASH_CMD_RE.fullmatch(part):
                guarded.append(
                    {"type": "math", "value": sanitize_math_latex(part, context=context)}
                )
            else:
                guarded.append({"type": "text", "value": part})
    return guarded


def _merge_adjacent(segments: list[dict[str, str]]) -> list[dict[str, str]]:
    merged: list[dict[str, str]] = []
    for seg in segments:
        val = seg["value"]
        if not val:
            continue
        if merged and merged[-1]["type"] == seg["type"]:
            if seg["type"] == "math":
                merged[-1]["value"] = f"{merged[-1]['value']} {val}".strip()
            else:
                merged[-1]["value"] += val
        else:
            merged.append(
                {
                    "type": seg["type"],
                    "value": val.strip() if seg["type"] == "math" else val,
                }
            )
    return merged


def to_rich_segments(text: str | None, *, context: str = "fallback") -> list[dict[str, str]]:
    """Fallback parser for legacy plain strings containing mixed Khmer and LaTeX."""
    if not text:
        return []

    raw_segments: list[dict[str, str]] = []
    for block in _DELIMITED_MATH_RE.split(text):
        if not block:
            continue
        if (block.startswith("$") and block.endswith("$")) or (
            block.startswith(r"\(") and block.endswith(r"\)")
        ):
            inner = block.strip("$")
            if inner.startswith(r"\(") and inner.endswith(r"\)"):
                inner = inner[2:-2]
            raw_segments.extend(_split_khmer_out_of_math(inner, context=context))
            continue

        for part in _KHMER_RUN_RE.split(block):
            if not part:
                continue
            if _KHMER_RUN_RE.fullmatch(part):
                raw_segments.append({"type": "text", "value": part})
            elif _is_math_chunk(part):
                leading = ""
                trailing = ""
                core = part
                while core.startswith("(") and core.count("(") > core.count(")"):
                    leading += "("
                    core = core[1:]
                while core.endswith(")") and core.count(")") > core.count("("):
                    trailing = ")" + trailing
                    core = core[:-1]
                if leading:
                    raw_segments.append({"type": "text", "value": leading})
                if core.strip():
                    raw_segments.extend(
                        _split_khmer_out_of_math(core.strip(), context=context)
                    )
                if trailing:
                    raw_segments.append({"type": "text", "value": trailing})
            else:
                raw_segments.append({"type": "text", "value": part})

    return _merge_adjacent(_final_backslash_guard(raw_segments, context=context))


def clean_step_math_latex(latex: str | None, *, context: str = "step_math") -> str | None:
    """Eliminate duplicate equals chains (= 0 = 0) and sanitize math LaTeX."""
    if latex is None:
        return None
    s = sanitize_math_latex(latex, context=context)
    if not s:
        return s

    parts = [p.strip() for p in s.split("=")]
    if len(parts) >= 3:
        deduped: list[str] = [parts[0]]
        for p in parts[1:]:
            if p and deduped[-1] == p:
                continue
            deduped.append(p)
        s = " = ".join(deduped).strip()
        if s.startswith("=") and not s.startswith("= "):
            s = "= " + s[1:].strip()

    return s


def _normalize_existing_segments(
    segments: list[dict[str, str]], *, context: str
) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    for seg in segments:
        if seg.get("type") == "math":
            normalized.extend(_split_khmer_out_of_math(seg.get("value", ""), context=context))
        else:
            normalized.append({"type": "text", "value": seg.get("value", "")})
    return _merge_adjacent(_final_backslash_guard(normalized, context=context))


def enrich_solution_segments(payload: dict[str, Any]) -> dict[str, Any]:
    """Ensure every response field has clean, sanitized RichSegments."""
    result = dict(payload)

    opening_km = result.get("opening_km") or ""
    conclusion_km = result.get("conclusion_km") or ""
    warning_km = result.get("warning_km")

    result["opening_segments"] = (
        _normalize_existing_segments(result["opening_segments"], context="opening")
        if result.get("opening_segments")
        else to_rich_segments(opening_km, context="opening")
    )
    result["conclusion_segments"] = (
        _normalize_existing_segments(result["conclusion_segments"], context="conclusion")
        if result.get("conclusion_segments")
        else to_rich_segments(conclusion_km, context="conclusion")
    )
    if result.get("warning_segments"):
        result["warning_segments"] = _normalize_existing_segments(
            result["warning_segments"], context="warning"
        )
    elif warning_km:
        result["warning_segments"] = to_rich_segments(warning_km, context="warning")
    else:
        result["warning_segments"] = []

    if result.get("final_answer_latex"):
        result["final_answer_latex"] = clean_step_math_latex(
            result["final_answer_latex"], context="final_answer"
        )

    enriched_steps: list[dict[str, Any]] = []
    for idx, step in enumerate(result.get("steps", []), start=1):
        st = dict(step)
        exam_text = st.get("exam_text_km") or st.get("title_km") or ""
        explanation = st.get("explanation_km") or ""
        rubric_tip = st.get("rubric_tip_km")

        st["exam_text_segments"] = (
            _normalize_existing_segments(st["exam_text_segments"], context=f"step_{idx}_title")
            if st.get("exam_text_segments")
            else to_rich_segments(exam_text, context=f"step_{idx}_title")
        )
        st["exam_text_km"] = exam_text or segments_to_plain_text(st["exam_text_segments"])

        st["explanation_segments"] = (
            _normalize_existing_segments(st["explanation_segments"], context=f"step_{idx}_coach")
            if st.get("explanation_segments")
            else to_rich_segments(explanation, context=f"step_{idx}_coach")
        )
        st["explanation_km"] = explanation or segments_to_plain_text(st["explanation_segments"])

        if st.get("rubric_tip_segments"):
            st["rubric_tip_segments"] = _normalize_existing_segments(
                st["rubric_tip_segments"], context=f"step_{idx}_rubric"
            )
            st["rubric_tip_km"] = rubric_tip or segments_to_plain_text(st["rubric_tip_segments"])
        elif rubric_tip:
            st["rubric_tip_segments"] = to_rich_segments(
                rubric_tip, context=f"step_{idx}_rubric"
            )
        else:
            st["rubric_tip_segments"] = []

        if st.get("math_latex"):
            st["math_latex"] = clean_step_math_latex(
                st["math_latex"], context=f"step_{idx}_math"
            )
        if st.get("sub_steps_latex"):
            st["sub_steps_latex"] = [
                clean_step_math_latex(sub, context=f"step_{idx}_sub_{s_idx}") or sub
                for s_idx, sub in enumerate(st["sub_steps_latex"], start=1)
            ]
        enriched_steps.append(st)

    result["steps"] = enriched_steps
    return result