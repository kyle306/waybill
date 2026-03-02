from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from extractor import DocumentExtractor, ExtractionAPIError, ExtractionParseError
from models import WaybillData


def _valid_payload() -> dict:
    return {
        "general_info": {
            "customer": "ACME Logistics",
            "load_id": "LD-1001",
            "revenue": 1200.5,
            "distance": 450.0,
            "tailer_type": "Dry Van",
            "tailer_length": 53.0,
            "customer_contact": "Alice",
            "customer_phone": "+1-555-0101",
            "customer_email": "alice@acme.com",
            "carrier_contact": "Bob",
            "carrier_phone": "+1-555-0202",
            "carrier_email": "bob@carrier.com",
        },
        "commodities": [
            {
                "commodity": "Electronics",
                "quantity": 10,
                "package_type": "Pallet",
                "weight": 1200.0,
            }
        ],
        "route_stops": [
            {
                "stop_type": "pickup",
                "full_address": "123 First St, City, ST",
                "date_time": "2026-02-27T10:00:00Z",
                "business_name": "Warehouse A",
                "operation_at_stop": "load",
                "commodity": "Electronics",
                "quantity": 10,
                "package_type": "Pallet",
                "special_instructions": "Dock 3",
            }
        ],
    }


def test_extract_from_pdf_bytes_success_with_multipage_context() -> None:
    pdf_bytes = b"%PDF-1.7 fake multipage bytes"
    payload = _valid_payload()
    mock_response = MagicMock(text=json.dumps(payload))
    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response

    with patch("extractor.genai") as genai_mock:
        genai_mock.GenerativeModel.return_value = mock_model

        extractor = DocumentExtractor()
        result = extractor.extract_from_pdf(pdf_bytes)

    assert isinstance(result, WaybillData)
    assert result.general_info.load_id == "LD-1001"
    assert len(result.commodities) == 1
    assert len(result.route_stops) == 1

    args, kwargs = mock_model.generate_content.call_args
    assert "generation_config" in kwargs
    assert kwargs["generation_config"]["response_mime_type"] == "application/json"
    sent_content = args[0]
    assert len(sent_content) == 2
    assert sent_content[1]["mime_type"] == "application/pdf"
    assert sent_content[1]["data"] == pdf_bytes


def test_extract_from_pdf_raises_on_invalid_json() -> None:
    mock_response = MagicMock(text="{invalid json")
    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response

    with patch("extractor.genai") as genai_mock:
        genai_mock.GenerativeModel.return_value = mock_model

        extractor = DocumentExtractor()
        with pytest.raises(ExtractionParseError):
            extractor.extract_from_pdf(b"%PDF-1.7")


def test_extract_from_pdf_raises_api_error() -> None:
    file_obj = io.BytesIO(b"%PDF-1.7")
    mock_model = MagicMock()
    mock_model.generate_content.side_effect = RuntimeError("429 quota exceeded")

    with patch("extractor.genai") as genai_mock:
        genai_mock.GenerativeModel.return_value = mock_model

        extractor = DocumentExtractor()
        with pytest.raises(ExtractionAPIError):
            extractor.extract_from_pdf(file_obj)


def test_extract_from_pdf_selects_available_model_from_list_models() -> None:
    payload = _valid_payload()
    selected_model = MagicMock()
    selected_model.generate_content.return_value = MagicMock(text=json.dumps(payload))

    fake_model_info = MagicMock()
    fake_model_info.name = "models/gemini-2.5-flash"
    fake_model_info.supported_generation_methods = ["generateContent"]

    with patch("extractor.genai") as genai_mock:
        genai_mock.GenerativeModel.return_value = selected_model
        genai_mock.list_models.return_value = [fake_model_info]

        extractor = DocumentExtractor(model_name="gemini-1.5-pro")
        result = extractor.extract_from_pdf(b"%PDF-1.7")

    assert isinstance(result, WaybillData)
    assert result.general_info.load_id == "LD-1001"
    genai_mock.GenerativeModel.assert_called_once_with("gemini-2.5-flash")


def test_extract_from_pdf_retries_when_first_result_is_mostly_empty() -> None:
    empty_payload = {"general_info": {}, "commodities": [], "route_stops": []}
    valid_payload = _valid_payload()
    mock_model = MagicMock()
    mock_model.generate_content.side_effect = [
        MagicMock(text=json.dumps(empty_payload)),
        MagicMock(text=json.dumps(valid_payload)),
    ]

    with patch("extractor.genai") as genai_mock:
        genai_mock.GenerativeModel.return_value = mock_model
        extractor = DocumentExtractor()
        result = extractor.extract_from_pdf(b"%PDF-1.7")

    assert isinstance(result, WaybillData)
    assert result.general_info.load_id == "LD-1001"
    assert mock_model.generate_content.call_count == 2
