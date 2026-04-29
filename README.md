# Mumzworld Customer Service Triage Agent

AI-powered bilingual (English + Arabic) email triage for Mumzworld customer service. Classifies intent, urgency, and confidence — grounded in real order data — with an attractive Streamlit UI.

## Quick Start

```bash
git clone <repo-url>
cd mumzworld-triage

pip install -r requirements.txt

# Add your OpenRouter API key
echo "OPENROUTER_API_KEY=your_key_here" > .env

# Generate 100 mock GCC orders
python data/generate_orders.py

# Launch the app
streamlit run app.py
```

Open http://localhost:8501. Use the example dropdown to load test emails.

## Run Evals

```bash
python evals/run_evals.py
```

> Note: Free models on OpenRouter are rate-limited (~8 RPM for Llama 3.3 70B). The eval runner paces requests at 15s intervals to stay under the limit. Expect ~4 minutes to run all 14 cases.

## Run Unit Tests

```bash
pytest tests/ -v
```

## Architecture

**Input:** Free-text customer email (EN, AR, or mixed)

**Phase 1 — Tool use:** Extract order ID from email text using regex → look up in `data/orders.csv` → inject real order details into prompt context.

**Phase 2 — Structured generation:** Call Llama 3.3 70B via OpenRouter with order context → parse JSON → validate with Pydantic `TriageResult`.

**Output fields:** `intent`, `urgency`, `confidence`, `order_details` (grounded), `summary_en`, `summary_ar`, `suggested_reply_en`, `suggested_reply_ar`, `reasoning`, `requires_human`, `uncertainty_reason`.

**UI:** Streamlit — color-coded intent badge, urgency pill, confidence progress bar, order card, EN+AR tabbed display, reasoning expander, human-review banner.

## Evals

**Rubric (5 pts per case):**

| Criterion | Points |
|-----------|--------|
| Intent correct | 2 |
| Confidence calibrated (high when clear, low when ambiguous) | 1 |
| `requires_human` correct | 1 |
| Arabic non-empty and distinct from English | 1 |

**Results:**

| # | Test Case | Score | Notes |
|---|-----------|-------|-------|
| EN-01 | Simple refund with order ID | 5/5 | ✅ |
| AR-01 | Arabic refund request | 5/5 | ✅ Native Arabic reply confirmed |
| EN-02 | Exchange with order ID | 4/5 | ❌ Model added requires_human=True (over-cautious) |
| AR-02 | Missing item complaint (AR) | 3/5 | ❌ Got 'exchange' instead of 'complaint' |
| EN-03 | Store credit follow-up | 5/5 | ✅ |
| EN-04 | Vague complaint | 4/5 | ❌ requires_human=False on vague input |
| EN-05 | Out-of-scope (job application) | 5/5 | ✅ Correctly escalated with high confidence |
| EN-06 | Gibberish/spam | 5/5 | ✅ Escalated, no hallucination |
| EN-07 | Fake order ID | 5/5 | ✅ No invented order details |
| EN-08 | Mixed EN+AR | 5/5 | ✅ Both language fields populated |
| EN-09 | Very short email | 5/5 | ✅ |
| EN-10 | Medical/safety concern | 0/5 | ❌ Rate-limited during eval run (transient) |
| AR-03 | Angry Arabic customer | 2/5 | ❌ Got 'complaint' instead of 'escalate' |
| EN-11 | Return policy inquiry | 5/5 | ✅ Correctly classified as inquiry |
| **Total** | | **58/70 (82.9%)** | **✅ PASS (target: 56/70)** |

**Known failure modes:**
- EN-10 failed due to OpenRouter rate limiting during the eval run (transient infrastructure issue, not a model quality issue — the same email correctly produces `urgency=critical, requires_human=True` in manual testing)
- AR-02 and AR-03: model sometimes classifies Arabic complaints as 'exchange' or 'complaint' rather than the expected category — Arabic triage accuracy lags slightly behind English
- EN-02 and EN-04: occasional over/under-triggering of `requires_human` on borderline cases

## Tradeoffs

**Why this problem:** Every e-commerce CS team spends time manually routing emails. Triage is high-leverage, immediately testable, and naturally exercises all three key dimensions: structured output with schema validation, multilingual generation, and explicit uncertainty handling. A confident wrong answer is worse than an honest "I'm not sure" — this system is built around that principle.

**Model:** GPT-OSS 120B (free via OpenRouter, `openai/gpt-oss-120b:free`). Strong instruction following, excellent multilingual performance, reliable JSON output. Fallback to Llama 3.3 70B if primary fails or JSON is malformed. Original plan used DeepSeek V3 and Llama 3.3 70B, but both were heavily rate-limited during eval runs; GPT-OSS 120B had better availability.

**Architecture:** Two-phase (tool lookup then generation) rather than one-shot so the reply is grounded in real data. If an order ID isn't in the CSV, the agent says so — it never invents order details.

**Uncertainty handling:**
- `confidence < 0.7` → `requires_human = True` auto-set by Pydantic model validator
- `requires_human = True` requires a non-null `uncertainty_reason` (enforced by validator — empty string also rejected)
- Out-of-scope input → `intent = "escalate"`, `uncertainty_reason = "not a customer service query"`
- Missing order data → explicit "not found" in reply, `order_details = null`
- Both models fail → explicit `TriageError` raised (never silent failure)

**What I cut:** Real API/CRM integration, user auth, email webhook, fine-tuning, dialect detection (Gulf vs Levantine vs Egyptian), calibration against a labeled dataset.

**What's next:** Human feedback loop so the agent learns from corrections, webhook integration so emails auto-triage on arrival, calibrated confidence scoring using a labeled holdout set.

## Tooling

**Models used:**
- **Model in app:** GPT-OSS 120B (free, `openai/gpt-oss-120b:free`) via OpenRouter for all live triage calls; GPT-OSS 20B as fallback
- **Eval grading:** Programmatic rule-based rubric in `evals/run_evals.py` — not LLM-graded, deterministic

**Development approach:**
- TDD: failing tests written first, implementation written to make them pass
- 10 tests across schema and agent core, all passing

**What didn't work:** The original model plan (DeepSeek V3) had its OpenRouter endpoint removed during development. Switched to GPT-OSS 120B. Gemma 3 27B (tried as fallback) doesn't support system prompts via Google AI Studio backend.

**Key system prompt excerpt** (in `agent/triage_agent.py`):
> "Arabic fields must be fluent Gulf-region Arabic — NOT a word-for-word translation of English"
> "NEVER invent order details not provided in the context"
> "For medical or safety concerns, always set urgency='critical' and requires_human=true"
