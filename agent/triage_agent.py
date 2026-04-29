import json
import os
import re
import time
import pandas as pd
from openai import OpenAI, RateLimitError
from dotenv import load_dotenv
from agent.schema import TriageResult

load_dotenv()

openai_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

MODEL = "openai/gpt-oss-120b:free"
FALLBACK_MODEL = "openai/gpt-oss-20b:free"

SYSTEM_PROMPT = """You are a customer service triage AI for Mumzworld, the largest e-commerce platform for mothers in the Middle East. You triage customer emails and produce structured JSON responses.

Return ONLY valid JSON — no markdown fences, no explanation, just the raw JSON object:

{
  "intent": one of ["refund", "exchange", "store_credit", "escalate", "inquiry", "complaint"],
  "urgency": one of ["low", "medium", "high", "critical"],
  "confidence": float 0.0–1.0,
  "order_id": string or null,
  "customer_name": string or null,
  "order_details": null,
  "summary_en": "1-2 sentence summary in English",
  "summary_ar": "ملخص من 1-2 جملة باللغة العربية الفصحى",
  "suggested_reply_en": "Full professional reply in English",
  "suggested_reply_ar": "رد مهني كامل باللغة العربية الفصحى",
  "reasoning": "Internal reasoning in English",
  "requires_human": boolean,
  "uncertainty_reason": string or null
}

Rules:
- Arabic fields must be fluent Gulf-region Arabic — NOT a word-for-word translation of English
- If the email is NOT a customer service query, set intent="escalate", requires_human=true, uncertainty_reason="not a customer service query"
- If intent is unclear, set confidence below 0.7, requires_human=true, uncertainty_reason explaining why
- NEVER invent order details not provided in the context
- If requires_human is true, uncertainty_reason MUST be a non-empty string
- For medical or safety concerns, always set urgency="critical" and requires_human=true"""


class TriageError(Exception):
    pass


class TriageAgent:
    def __init__(self, orders_csv: str = "data/orders.csv"):
        try:
            self.orders_df = pd.read_csv(orders_csv)
        except FileNotFoundError:
            self.orders_df = pd.DataFrame()

    def _lookup_order(self, order_id: str) -> dict:
        if self.orders_df.empty:
            return {"error": "order not found"}
        row = self.orders_df[self.orders_df["order_id"] == order_id.upper()]
        if row.empty:
            return {"error": "order not found"}
        return row.iloc[0].to_dict()

    def _lookup_customer(self, query: str) -> dict:
        if self.orders_df.empty:
            return {"error": "customer not found"}
        mask = (
            self.orders_df["customer_name"].str.contains(query, case=False, na=False)
            | self.orders_df["customer_email"].str.contains(query, case=False, na=False)
        )
        matches = self.orders_df[mask]
        if matches.empty:
            return {"error": "customer not found"}
        return {"orders": matches.head(3).to_dict(orient="records")}

    def _extract_order_id(self, text: str) -> str | None:
        match = re.search(r"\bMZ\d{5,}\b", text, re.IGNORECASE)
        return match.group(0).upper() if match else None

    def triage(self, email_text: str) -> TriageResult:
        order_id = self._extract_order_id(email_text)
        order_context = ""
        order_details = None

        if order_id:
            lookup = self._lookup_order(order_id)
            if "error" not in lookup:
                order_details = lookup
                order_context = (
                    f"\n\n[ORDER LOOKUP — {order_id}]\n"
                    + json.dumps(lookup, ensure_ascii=False, indent=2)
                )
            else:
                order_context = f"\n\n[ORDER LOOKUP — {order_id}: not found in system]"

        user_message = f"Triage this customer email:\n\n{email_text}{order_context}"

        last_error: Exception | None = None
        for model in [MODEL, FALLBACK_MODEL]:
            # Retry up to 3 times on rate limit for each model
            for attempt in range(3):
                try:
                    response = openai_client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_message},
                        ],
                        temperature=0.1,
                        max_tokens=1500,
                    )
                    raw = response.choices[0].message.content.strip()
                    raw = re.sub(r"^```(?:json)?\n?", "", raw)
                    raw = re.sub(r"\n?```$", "", raw)
                    data = json.loads(raw)
                    if order_details:
                        data["order_details"] = order_details
                    return TriageResult(**data)
                except RateLimitError as e:
                    wait = 15 * (attempt + 1)
                    time.sleep(wait)
                    last_error = e
                    continue
                except (json.JSONDecodeError, ValueError) as e:
                    last_error = e
                    break  # parse failure — skip to fallback model
                except Exception as e:
                    last_error = e
                    break  # any other error — skip to fallback model

        raise TriageError(f"All models failed: {last_error}") from last_error
