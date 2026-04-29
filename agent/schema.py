from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from typing import Optional, Literal, Dict, Any

HUMAN_REVIEW_CONFIDENCE_THRESHOLD = 0.7


class TriageResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    intent: Literal["refund", "exchange", "store_credit", "escalate", "inquiry", "complaint"]
    urgency: Literal["low", "medium", "high", "critical"]
    confidence: float
    order_id: Optional[str] = None
    customer_name: Optional[str] = None
    order_details: Optional[Dict[str, Any]] = None
    summary_en: str = Field(min_length=1)
    summary_ar: str = Field(min_length=1)
    suggested_reply_en: str = Field(min_length=1)
    suggested_reply_ar: str = Field(min_length=1)
    reasoning: str = Field(min_length=1)
    requires_human: bool
    uncertainty_reason: Optional[str] = None

    @field_validator("confidence")
    @classmethod
    def confidence_in_range(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"confidence must be 0.0–1.0, got {v}")
        return round(v, 3)

    @model_validator(mode="before")
    @classmethod
    def check_consistency(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        needs_human = (
            data.get("confidence", 1.0) < HUMAN_REVIEW_CONFIDENCE_THRESHOLD
            or data.get("urgency") == "critical"
        )
        if needs_human and not data.get("requires_human"):
            data["requires_human"] = True
        if data.get("requires_human") and not data.get("uncertainty_reason"):
            raise ValueError(
                "uncertainty_reason is required when requires_human is True "
                "(auto-set because confidence < 0.7 or urgency == 'critical')"
            )
        return data
