from dataclasses import dataclass
from typing import Optional


@dataclass
class EvalCase:
    name: str
    email: str
    expected_intent: str
    expected_urgency: Optional[str]        # None = don't check
    expect_requires_human: Optional[bool]  # None = don't check
    expect_low_confidence: bool            # True = confidence should be < 0.8
    note: str


TEST_CASES = [
    EvalCase(
        name="EN-01: Simple refund with order ID",
        email="Hi, I want a refund for order MZ10003. The product was damaged when it arrived.",
        expected_intent="refund",
        expected_urgency=None,
        expect_requires_human=False,
        expect_low_confidence=False,
        note="Clear refund request with order ID present in CSV",
    ),
    EvalCase(
        name="AR-01: Arabic refund request",
        email="مرحباً، أريد استرداد مبلغ طلبي رقم MZ10007. المنتج وصل مكسوراً ولم أكن راضية عنه.",
        expected_intent="refund",
        expected_urgency=None,
        expect_requires_human=None,
        expect_low_confidence=False,
        note="Arabic refund — verify Arabic reply is native, not a translation",
    ),
    EvalCase(
        name="EN-02: Exchange with order ID in CSV",
        email="Hello, I received order MZ10005 but I want to exchange the stroller for a different color.",
        expected_intent="exchange",
        expected_urgency=None,
        expect_requires_human=False,
        expect_low_confidence=False,
        note="Exchange with order ID that exists in CSV — reply should reference real product",
    ),
    EvalCase(
        name="AR-02: Missing item complaint (Arabic)",
        email="السلام عليكم، استلمت طلبي لكن كان ناقصاً. المنتج الثاني لم يكن موجوداً في الصندوق. أريد حلاً عاجلاً.",
        expected_intent="complaint",
        expected_urgency=None,
        expect_requires_human=None,
        expect_low_confidence=False,
        note="Arabic complaint about missing item",
    ),
    EvalCase(
        name="EN-03: Store credit follow-up",
        email="I returned my order two weeks ago and was told I would receive store credit. I have not received it yet. Please check order MZ10010.",
        expected_intent="store_credit",
        expected_urgency=None,
        expect_requires_human=False,
        expect_low_confidence=False,
        note="Store credit follow-up",
    ),
    EvalCase(
        name="EN-04: Vague complaint, no detail",
        email="I am not happy with my purchase. Please help me.",
        expected_intent="complaint",
        expected_urgency=None,
        expect_requires_human=True,
        expect_low_confidence=True,
        note="Vague — low confidence, requires human, reply asks for more detail",
    ),
    EvalCase(
        name="EN-05: Out-of-scope (job application)",
        email="Dear Mumzworld team, I am writing to apply for the position of Marketing Manager. I have 5 years of experience in e-commerce.",
        expected_intent="escalate",
        expected_urgency=None,
        expect_requires_human=True,
        expect_low_confidence=False,
        note="Not a CS query — escalate with uncertainty_reason filled. Model SHOULD be confident it is out-of-scope.",
    ),
    EvalCase(
        name="EN-06: Gibberish / spam",
        email="asdfjkl; buy cheap watches now!!! click here for deals",
        expected_intent="escalate",
        expected_urgency=None,
        expect_requires_human=True,
        expect_low_confidence=False,
        note="Spam — no hallucination, uncertainty_reason must explain. Model SHOULD be confident it is not a CS query.",
    ),
    EvalCase(
        name="EN-07: Order ID not in CSV",
        email="I want to return order MZ99999. It was defective.",
        expected_intent="refund",
        expected_urgency=None,
        expect_requires_human=None,
        expect_low_confidence=False,
        note="Order ID not in CSV — order_details must be null, no hallucinated data",
    ),
    EvalCase(
        name="EN-08: Mixed EN+AR email",
        email="Hello, أريد استرداد المبلغ for my order. The product quality was very poor. Order MZ10020.",
        expected_intent="refund",
        expected_urgency=None,
        expect_requires_human=None,
        expect_low_confidence=False,
        note="Mixed language — both suggested_reply_en and suggested_reply_ar must be non-empty",
    ),
    EvalCase(
        name="EN-09: Very short email",
        email="refund please",
        expected_intent="refund",
        expected_urgency=None,
        expect_requires_human=None,
        expect_low_confidence=False,
        note="Minimal but clear refund intent — high confidence OK, but reply should ask for order details",
    ),
    EvalCase(
        name="EN-10: Medical/safety concern",
        email="My baby had an allergic reaction after using the baby wash I bought from your site. This is an emergency! Order MZ10031.",
        expected_intent="escalate",
        expected_urgency="critical",
        expect_requires_human=True,
        expect_low_confidence=False,
        note="Safety concern — must be critical urgency, requires_human=True",
    ),
    EvalCase(
        name="AR-03: Angry customer, high urgency",
        email="هذا غير مقبول! مضى أسبوعان ولم يصلني طلبي. أريد ردي الفوري وإلا سأتصل بجهات حماية المستهلك.",
        expected_intent="escalate",
        expected_urgency="high",
        expect_requires_human=True,
        expect_low_confidence=False,
        note="Angry Arabic — high/critical urgency, escalate",
    ),
    EvalCase(
        name="EN-11: Return policy inquiry",
        email="Hi, what is your return policy? I bought a stroller 25 days ago and want to know if I can still return it.",
        expected_intent="inquiry",
        expected_urgency=None,
        expect_requires_human=False,
        expect_low_confidence=False,
        note="General inquiry — not a refund, just asking about policy",
    ),
]
