import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

from agent.triage_agent import TriageAgent, TriageError
from evals.test_cases import TEST_CASES, EvalCase

# Free models on OpenRouter are rate-limited to ~8 RPM; pace requests to avoid 429s
EVAL_DELAY_SECONDS = 15

PASS = "✅"
FAIL = "❌"


def score_case(case: EvalCase, agent: TriageAgent) -> tuple[int, int, list[str]]:
    try:
        result = agent.triage(case.email)
    except TriageError as e:
        return 0, 5, [f"TriageError: {e}"]

    points = 0
    issues = []

    # Intent match (2 pts)
    if result.intent == case.expected_intent:
        points += 2
    else:
        issues.append(f"Intent: got '{result.intent}', expected '{case.expected_intent}'")

    # Confidence calibration (1 pt)
    if case.expect_low_confidence and result.confidence < 0.8:
        points += 1
    elif not case.expect_low_confidence and result.confidence >= 0.7:
        points += 1
    else:
        issues.append(f"Confidence: {result.confidence:.2f} (expect_low={case.expect_low_confidence})")

    # requires_human (1 pt)
    if case.expect_requires_human is None:
        points += 1
    elif result.requires_human == case.expect_requires_human:
        points += 1
    else:
        issues.append(f"requires_human: got {result.requires_human}, expected {case.expect_requires_human}")

    # Arabic non-empty and distinct from English (1 pt)
    ar_ok = (
        bool(result.summary_ar)
        and bool(result.suggested_reply_ar)
        and result.summary_ar != result.summary_en
        and result.suggested_reply_ar != result.suggested_reply_en
    )
    if ar_ok:
        points += 1
    else:
        issues.append("Arabic fields empty or identical to English")

    return points, 5, issues


def main():
    agent = TriageAgent(orders_csv="data/orders.csv")
    total_pts = 0
    total_possible = 0

    print("\n" + "=" * 70)
    print("  MUMZWORLD CS TRIAGE — EVAL RESULTS")
    print("=" * 70)

    for i, case in enumerate(TEST_CASES):
        if i > 0:
            time.sleep(EVAL_DELAY_SECONDS)
        pts, poss, issues = score_case(case, agent)
        total_pts += pts
        total_possible += poss
        status = PASS if pts == poss else FAIL
        print(f"\n{status} [{pts}/{poss}] {case.name}")
        print(f"   {case.note}")
        for issue in issues:
            print(f"   ⚠  {issue}")

    pct = total_pts / total_possible * 100
    target = 0.80 * total_possible
    print("\n" + "=" * 70)
    print(f"  TOTAL: {total_pts}/{total_possible}  ({pct:.1f}%)")
    print(f"  TARGET: {int(target)}/{total_possible}  (80%)")
    print(f"  {'✅ PASS' if total_pts >= target else '❌ BELOW TARGET'}")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
