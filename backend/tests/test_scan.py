from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_scan_rejects_unsupported_mime_type() -> None:
    res = client.post(
        "/api/scan",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert res.status_code == 422
    assert res.json()["error_code"] == "INVALID_IMAGE"


def test_scan_extracts_latex_with_mocked_gemini(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    fake_resp = MagicMock()
    fake_resp.text = '{"latex": "\\\\lim_{x \\\\to 2} \\\\frac{x^2 - 4}{x - 2}", "confidence": "high", "notes_km": ""}'

    with patch("app.services.scanner.genai.Client") as mock_client_cls:
        mock_client = mock_client_cls.return_value
        mock_client.models.generate_content.return_value = fake_resp

        res = client.post(
            "/api/scan",
            files={"file": ("exam.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["latex"] == r"\lim_{x \to 2} \frac{x^2 - 4}{x - 2}"
    assert body["confidence"] == "high"