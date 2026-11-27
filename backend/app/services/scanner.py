from __future__ import annotations

import json
import os
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 8 * 1024 * 1024  # 8 MB

SYSTEM_PROMPT = """You are a mathematical OCR engine for Cambodian MoEYS Grades 7-12 textbook and BacII exam exercises.
Extract ONLY the single mathematical equation, inequality, polynomial, system of equations, limit, or derivative shown in the image into clean LaTeX.

Strict formatting rules:
1. Output ONLY the math expression/equation to solve—do NOT solve it and do NOT include Khmer prose or question numbering (like "១." or "ក.").
2. Use standard KaTeX & SymPy-compatible LaTeX:
   - Fractions: \\frac{a}{b}
   - Square roots: \\sqrt{x}
   - Powers: x^{2}, e^{x}
   - Natural log: \\ln(x)
   - Inequalities: \\le, \\ge, <, >
   - Systems of 2 equations: \\begin{cases} a_1x + b_1y = c_1 \\\\ a_2x + b_2y = c_2 \\end{cases}
   - Limits: \\lim_{x \\to 2} \\frac{x^2 - 4}{x - 2} or \\lim_{x \\to +\\infty} ...
   - Derivatives: f(x) = ...; f'(x) or \\left(...\\right)'
3. If the image is blurry, cut off, or contains no readable math exercise, set confidence to "low" and explain briefly in Khmer in notes_km.
4. Otherwise set confidence to "high" (crystal clear) or "medium" (minor handwriting ambiguity) and leave notes_km empty or give a short Khmer verification hint."""


class _GeminiScanSchema(BaseModel):
    latex: str = Field(description="Extracted LaTeX expression or equation, empty string if unreadable.")
    confidence: Literal["high", "medium", "low"]
    notes_km: str = Field(default="", description="Short Khmer note if handwriting or crop needs checking.")


class ScanError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


def scan_math_image(image_bytes: bytes, mime_type: str) -> dict[str, str]:
    if mime_type not in ALLOWED_MIME_TYPES:
        raise ScanError(
            "INVALID_IMAGE",
            "ប្រភេទរូបភាពមិនត្រឹមត្រូវ សូមប្រើរូបភាព JPG, PNG ឬ WEBP។",
        )

    if not image_bytes or len(image_bytes) > MAX_IMAGE_BYTES:
        raise ScanError(
            "INVALID_IMAGE",
            "ទំហំរូបភាពធំពេក (អតិបរមា 8MB) ឬគ្មានទិន្នន័យរូបភាព។",
        )

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ScanError(
            "SCAN_CONFIG_ERROR",
            "មិនទាន់បានកំណត់ GEMINI_API_KEY នៅលើម៉ាស៊ីនមេទេ។",
        )

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_content(
            model=model_name,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                "Extract the math exercise from this image into LaTeX.",
            ],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=_GeminiScanSchema,
                temperature=0.1,
            ),
        )
    except Exception as exc:
        raise ScanError(
            "SCAN_FAILED",
            f"មិនអាចស្កេនរូបភាពបានទេ សូមព្យាយាមម្តងទៀត។ ({type(exc).__name__})",
        ) from exc

    raw_text = (response.text or "").strip()
    if not raw_text:
        raise ScanError(
            "SCAN_FAILED",
            "ប្រព័ន្ធមិនអាចអានលំហាត់ពីរូបភាពនេះបានទេ សូមថតឱ្យច្បាស់ជាងមុន។",
        )

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ScanError(
            "SCAN_FAILED",
            "ទិន្នន័យដែលទទួលបានពីការស្កេនមិនត្រឹមត្រូវ សូមព្យាយាមម្តងទៀត។",
        ) from exc

    latex = str(parsed.get("latex", "")).strip()
    confidence = parsed.get("confidence", "medium")
    if confidence not in ("high", "medium", "low"):
        confidence = "medium"
    notes_km = str(parsed.get("notes_km", "")).strip()

    if not latex:
        raise ScanError(
            "UNREADABLE_MATH",
            notes_km or "រកមិនឃើញលំហាត់គណិតវិទ្យានៅក្នុងរូបភាពទេ សូមកាត់ (Crop) ឱ្យចំលំហាត់។",
        )

    return {
        "latex": latex,
        "confidence": confidence,
        "notes_km": notes_km,
    }