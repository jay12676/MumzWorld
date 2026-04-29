import pytest
from pydantic import ValidationError
from agent.schema import TriageResult


def make_valid_result(**overrides):
    base = {
        "intent": "refund",
        "urgency": "medium",
        "confidence": 0.85,
        "summary_en": "Customer wants a refund.",
        "summary_ar": "العميل يريد استرداد المبلغ.",
        "suggested_reply_en": "We have received your refund request.",
        "suggested_reply_ar": "لقد تلقينا طلب الاسترداد الخاص بك.",
        "reasoning": "The email explicitly requests a refund.",
        "requires_human": False,
    }
    base.update(overrides)
    return base


def test_valid_result():
    result = TriageResult(**make_valid_result())
    assert result.intent == "refund"
    assert result.confidence == 0.85


def test_confidence_above_one_raises():
    with pytest.raises(ValidationError):
        TriageResult(**make_valid_result(confidence=1.5))


def test_confidence_negative_raises():
    with pytest.raises(ValidationError):
        TriageResult(**make_valid_result(confidence=-0.1))


def test_requires_human_true_needs_uncertainty_reason():
    with pytest.raises(ValidationError):
        TriageResult(**make_valid_result(
            confidence=0.5,
            requires_human=True,
            uncertainty_reason=None,
        ))


def test_requires_human_true_with_reason_valid():
    result = TriageResult(**make_valid_result(
        confidence=0.5,
        requires_human=True,
        uncertainty_reason="Insufficient context to determine intent.",
    ))
    assert result.requires_human is True
    assert result.uncertainty_reason is not None


def test_invalid_intent_raises():
    with pytest.raises(ValidationError):
        TriageResult(**make_valid_result(intent="cancel"))


def test_invalid_urgency_raises():
    with pytest.raises(ValidationError):
        TriageResult(**make_valid_result(urgency="super_urgent"))


def test_low_confidence_auto_sets_requires_human():
    result = TriageResult(**make_valid_result(
        confidence=0.6,
        requires_human=False,
        uncertainty_reason="Not enough context.",
    ))
    assert result.requires_human is True


def test_critical_urgency_auto_sets_requires_human():
    result = TriageResult(**make_valid_result(
        urgency="critical",
        confidence=0.9,
        requires_human=False,
        uncertainty_reason="Safety concern requires escalation.",
    ))
    assert result.requires_human is True


def test_requires_human_empty_string_reason_raises():
    with pytest.raises(ValidationError):
        TriageResult(**make_valid_result(
            confidence=0.5,
            requires_human=True,
            uncertainty_reason="",
        ))
