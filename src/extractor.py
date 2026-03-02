from __future__ import annotations

import json
from pathlib import Path
from typing import Any, BinaryIO

from pydantic import ValidationError

from models import WaybillData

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
        model_name: str = "gemini-2.5-flash",
        schema_path: str | Path = ".ai_docs/waybill_schema.json",
    ) -> None:
        self.model_name = model_name
        self.schema_path = Path(schema_path)
        self.schema = self._load_schema(self.schema_path)

    def extract_from_pdf(self, pdf_data: bytes | BinaryIO) -> WaybillData:
        pdf_bytes = self._normalize_pdf_input(pdf_data)
        document_context = self._build_document_context(pdf_bytes)
        content: list[Any] = [self._build_prompt(strict=False), *document_context]
        raw_text = self._call_gemini_with_fallback(content)
        result = self._parse_and_validate(raw_text)

        if self._is_mostly_empty_result(result):
            retry_content: list[Any] = [self._build_prompt(strict=True), *document_context]
            retry_text = self._call_gemini_with_fallback(retry_content)
            retry_result = self._parse_and_validate(retry_text)
            if self._is_mostly_empty_result(retry_result):
                raise ExtractionValidationError(
                    "Gemini returned mostly empty JSON (null fields / empty arrays)."
                )
            return retry_result

        return result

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

    def _build_document_context(self, pdf_bytes: bytes) -> list[Any]:
        return [{"mime_type": "application/pdf", "data": pdf_bytes}]

    def _build_prompt(self, strict: bool) -> str:
        strict_rule = (
            "Re-read all pages carefully and fill every extractable field with concrete values. "
            "Do not return an all-null object or empty arrays when values exist in the document."
            if strict
            else "Extract all available values from all pages."
        )
        return (
            "You are extracting waybill data from a multi-page PDF. "
            "Use all pages as one unified context. "
            f"{strict_rule} "
            "Return exactly one JSON object with no markdown fences. "
            "Follow this schema:\n"
            f"{json.dumps(self.schema, ensure_ascii=False)}"
        )

    def _call_gemini_with_fallback(self, content: list[Any]) -> str:
        if genai is None:
            raise ExtractionDependencyError("google-generativeai is not installed")

        candidates = self._build_model_candidates()
        last_error: Exception | None = None
        generation_config = {
            "response_mime_type": "application/json",
        }

        for model_name in candidates:
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(content, generation_config=generation_config)
                return getattr(response, "text", "")
            except Exception as exc:
                last_error = exc
                if self._is_not_found_error(exc):
                    for discovered_model in self._discover_model_fallbacks():
                        if discovered_model not in candidates:
                            candidates.append(discovered_model)
                    continue
                raise ExtractionAPIError(
                    f"Gemini API call failed: {exc.__class__.__name__}: {exc}"
                ) from exc

        if last_error is not None:
            raise ExtractionAPIError(
                f"Gemini API call failed: {last_error.__class__.__name__}: {last_error}"
            ) from last_error

        raise ExtractionAPIError("Gemini API call failed: no model candidates available")

    def _build_model_candidates(self) -> list[str]:
        preferred = [
            self.model_name,
            "gemini-2.5-flash",
            "gemini-flash-latest",
            "gemini-2.0-flash",
        ]
        available = self._discover_model_fallbacks()
        if available:
            return [name for name in preferred if name in available] + [
                name for name in available if name not in preferred
            ]
        return preferred

    def _discover_model_fallbacks(self) -> list[str]:
        model_names: list[str] = []
        try:
            for model in genai.list_models():
                methods = getattr(model, "supported_generation_methods", []) or []
                name = getattr(model, "name", "")
                if "generateContent" in methods and isinstance(name, str) and name.startswith("models/"):
                    short_name = name.split("/", 1)[1]
                    if short_name.startswith("gemini"):
                        model_names.append(short_name)
        except Exception:
            return []
        return model_names

    def _is_not_found_error(self, exc: Exception) -> bool:
        text = f"{exc.__class__.__name__}: {exc}".lower()
        return "notfound" in text or "not found" in text or "404" in text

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

    def _is_mostly_empty_result(self, data: WaybillData) -> bool:
        general_info_values = [
            data.general_info.customer,
            data.general_info.load_id,
            data.general_info.revenue,
            data.general_info.distance,
            data.general_info.customer_contact,
            data.general_info.customer_phone,
            data.general_info.customer_email,
            data.general_info.carrier_contact,
            data.general_info.carrier_phone,
            data.general_info.carrier_email,
        ]
        non_empty_general = sum(1 for value in general_info_values if value not in (None, "", 0, 0.0))
        has_line_items = bool(data.commodities) or bool(data.route_stops)
        return non_empty_general < 2 and not has_line_items

    def _extract_json_text(self, text: str) -> str:
        cleaned = (text or "").strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
        return cleaned.strip()
