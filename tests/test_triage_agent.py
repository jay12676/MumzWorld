import pytest
import json
import os
import pandas as pd
from unittest.mock import patch, MagicMock
from agent.schema import TriageResult
from agent.triage_agent import TriageAgent, TriageError

MOCK_VALID_JSON = json.dumps({
    "intent": "refund",
    "urgency": "medium",
    "confidence": 0.92,
    "order_id": "MZ10005",
    "customer_name": "Sarah",
    "order_details": None,
    "summary_en": "Customer requests a refund for order MZ10005.",
    "summary_ar": "العميلة تطلب استرداد المبلغ للطلب رقم MZ10005.",
    "suggested_reply_en": "Dear Sarah, we have received your refund request for order MZ10005.",
    "suggested_reply_ar": "عزيزتي سارة، لقد تلقينا طلب الاسترداد الخاص بك للطلب رقم MZ10005.",
    "reasoning": "Email explicitly mentions refund and provides order ID.",
    "requires_human": False,
    "uncertainty_reason": None,
})


def mock_completion(content: str):
    msg = MagicMock()
    msg.content = content
    choice = MagicMock()
    choice.message = msg
    resp = MagicMock()
    resp.choices = [choice]
    return resp


@pytest.fixture
def csv_agent(tmp_path):
    csv_path = tmp_path / "orders.csv"
    df = pd.DataFrame([{
        "order_id": "MZ10000",
        "customer_name": "فاطمة الزهراني",
        "customer_email": "fatima@example.com",
        "product_name": "Chicco Baby Stroller Trio",
        "category": "Strollers",
        "amount_aed": 950.0,
        "status": "delivered",
        "city": "Dubai",
        "country": "UAE",
        "order_date": "2026-03-01",
    }])
    df.to_csv(str(csv_path), index=False)
    return TriageAgent(orders_csv=str(csv_path))


@patch("agent.triage_agent.openai_client")
def test_triage_returns_valid_result(mock_client, csv_agent):
    mock_client.chat.completions.create.return_value = mock_completion(MOCK_VALID_JSON)
    result = csv_agent.triage("Please refund my order MZ10005, it was damaged.")
    assert isinstance(result, TriageResult)
    assert result.intent == "refund"


@patch("agent.triage_agent.openai_client")
def test_malformed_json_raises_triage_error(mock_client, csv_agent):
    mock_client.chat.completions.create.return_value = mock_completion("not valid json {{ }")
    with pytest.raises(TriageError):
        csv_agent.triage("Please refund me")


def test_lookup_order_found(csv_agent):
    result = csv_agent._lookup_order("MZ10000")
    assert "order_id" in result
    assert result["order_id"] == "MZ10000"


def test_lookup_order_not_found(csv_agent):
    result = csv_agent._lookup_order("MZ99999")
    assert result["error"] == "order not found"


def test_extract_order_id_found(csv_agent):
    assert csv_agent._extract_order_id("My order MZ10023 is missing") == "MZ10023"


def test_extract_order_id_not_found(csv_agent):
    assert csv_agent._extract_order_id("I want a refund please") is None
