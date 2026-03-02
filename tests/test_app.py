from __future__ import annotations

import io
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

try:
    from streamlit.testing.v1 import AppTest

    STREAMLIT_AVAILABLE = True
except ModuleNotFoundError:
    AppTest = None
    STREAMLIT_AVAILABLE = False

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from models import WaybillData


def _fake_waybill_data() -> WaybillData:
    return WaybillData.model_validate(
        {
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
    )


@pytest.mark.skipif(not STREAMLIT_AVAILABLE, reason="streamlit is not installed")
def test_app_blocks_when_api_key_missing() -> None:
    at = AppTest.from_file("app.py")
    at.run()

    assert at.exception == []
    assert len(at.info) >= 1
    assert "API Key" in at.info[0].value


@pytest.mark.skipif(not STREAMLIT_AVAILABLE, reason="streamlit is not installed")
def test_app_renders_dataframe_when_extraction_succeeds() -> None:
    fake_result = _fake_waybill_data()
    fake_upload = io.BytesIO(b"%PDF-1.7 fake")
    fake_upload.name = "waybill.pdf"

    with patch("streamlit.file_uploader", return_value=fake_upload), patch(
        "extractor.DocumentExtractor"
    ) as extractor_cls:
        extractor_instance = MagicMock()
        extractor_instance.extract_from_pdf.return_value = fake_result
        extractor_cls.return_value = extractor_instance

        at = AppTest.from_file("app.py")
        at.run()
        at.sidebar.text_input[0].set_value("test-api-key")
        at.run()
        at.button[0].click()
        at.run()

    assert at.exception == []
    assert len(at.dataframe) >= 1
    extractor_instance.extract_from_pdf.assert_called_once()
