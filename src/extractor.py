from __future__ import annotations

import json
from pathlib import Path
from typing import Any, BinaryIO

from pydantic import ValidationError

from models import WaybillData

try:
    from pdf2image import convert_from_bytes
except Exception:  # pragma: no cover - tested via mocking
    convert_from_bytes = None

try:
    import google.generativeai as genai
except Exception:  # pragma: no cover - tested via mocking
    genai = None


class ExtractionError(Exception):
    pass


class ExtractionDependencyError(ExtractionError):
    pass


class ExtractionAPIError(ExtractionError):
    pass


class ExtractionParseError(ExtractionError):
    pass


class ExtractionValidationError(ExtractionError):
    pass


class DocumentExtractor:
    def __init__(
        self,
        model_name: str = "gemini-1.5-pro",
        schema_path: str | Path = ".ai_docs/waybill_schema.json",
    ) -> None:
        self.model_name = model_name
        self.schema_path = Path(schema_path)
        self.schema = self._load_schema(self.schema_path)

    def extract_from_pdf(self, pdf_data: bytes | BinaryIO) -> WaybillData:
        pdf_bytes = self._normalize_pdf_input(pdf_data)
        pages = self._pdf_to_images(pdf_bytes)

        prompt = (
            "Extract logistics waybill data from all provided PDF pages as one unified context. "
            "Return ONLY one JSON object that strictly follows this schema:\n"
            f"{json.dumps(self.schema, ensure_ascii=False)}"
        )

        content: list[Any] = [prompt, *pages]

        try:
            if genai is None:
                raise ExtractionDependencyError("google-generativeai is not installed")

            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(content)
            raw_text = getattr(response, "text", "")
        except ExtractionDependencyError:
            raise
        except Exception as exc:
            raise ExtractionAPIError("Gemini API call failed") from exc

        return self._parse_and_validate(raw_text)

    def _load_schema(self, path: Path) -> dict[str, Any]:
        return json.loads(path.read_text(encoding="utf-8"))

    def _normalize_pdf_input(self, pdf_data: bytes | BinaryIO) -> bytes:
        if isinstance(pdf_data, bytes):
            return pdf_data

        if hasattr(pdf_data, "read"):
            data = pdf_data.read()
            if not isinstance(data, bytes):
                raise ExtractionParseError("PDF file object must return bytes")
            return data

        raise ExtractionParseError("pdf_data must be bytes or a binary file object")

    def _pdf_to_images(self, pdf_bytes: bytes) -> list[Any]:
        if convert_from_bytes is None:
            raise ExtractionDependencyError("pdf2image is not installed")

        pages = convert_from_bytes(pdf_bytes)
        if not pages:
            raise ExtractionParseError("No pages found in PDF")
        return pages

    def _parse_and_validate(self, response_text: str) -> WaybillData:
        json_text = self._extract_json_text(response_text)

        try:
            parsed = json.loads(json_text)
        except json.JSONDecodeError as exc:
            raise ExtractionParseError("Gemini returned invalid JSON") from exc

        try:
            return WaybillData.model_validate(parsed)
        except ValidationError as exc:
            raise ExtractionValidationError("Gemini JSON failed schema validation") from exc

    def _extract_json_text(self, text: str) -> str:
        cleaned = (text or "").strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
        return cleaned.strip()
