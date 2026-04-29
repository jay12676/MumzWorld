import streamlit as st
from agent.triage_agent import TriageAgent, TriageError
from agent.schema import TriageResult

st.set_page_config(
    page_title="Mumzworld CS Triage",
    page_icon="👶",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&family=Inter:wght@400;500;600&display=swap');

.main { background-color: #fdf8f9; }
.stApp { font-family: 'Inter', sans-serif; }

.mw-header {
    background: linear-gradient(135deg, #e91e8c 0%, #c2185b 50%, #1a9bbd 100%);
    padding: 1.5rem 2rem; border-radius: 12px; margin-bottom: 1.5rem; color: white;
}
.mw-header h1 { margin: 0; font-size: 1.8rem; font-weight: 700; }
.mw-header p { margin: 0.3rem 0 0; opacity: 0.9; font-size: 0.95rem; }

.intent-badge {
    display: inline-block; padding: 0.35rem 0.9rem; border-radius: 20px;
    font-weight: 600; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.05em;
}
.urgency-pill {
    display: inline-block; padding: 0.25rem 0.75rem; border-radius: 12px;
    font-weight: 500; font-size: 0.85rem;
}
.result-card {
    background: white; border-radius: 12px; padding: 1.25rem; margin-bottom: 1rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06); border: 1px solid #f0e6ea; color: #1a1a1a;
}
.arabic-text {
    font-family: 'Cairo', 'Arial Unicode MS', sans-serif;
    direction: rtl; text-align: right; font-size: 1rem; line-height: 1.8; color: #2d2d2d;
}
.human-review-banner {
    background: #fff3cd; border: 1px solid #ffc107; border-left: 4px solid #dc3545;
    border-radius: 8px; padding: 0.75rem 1rem; margin-bottom: 1rem;
    color: #721c24; font-weight: 500;
}
.order-card {
    background: #f0f7ff; border: 1px solid #b3d4f5; border-radius: 8px;
    padding: 0.75rem 1rem; margin-bottom: 1rem; font-size: 0.9rem;
}
.section-label {
    font-size: 0.75rem; font-weight: 600; text-transform: uppercase;
    letter-spacing: 0.08em; color: #888; margin-bottom: 0.5rem;
}
.placeholder-box {
    display: flex; align-items: center; justify-content: center;
    height: 300px; color: #bbb; flex-direction: column;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="mw-header">
    <h1>👶 Mumzworld CS Triage</h1>
    <p>AI-powered bilingual customer service email classifier &nbsp;·&nbsp; English &amp; Arabic</p>
</div>
""", unsafe_allow_html=True)

INTENT_COLORS = {
    "refund":       ("#dc3545", "#fff5f5"),
    "exchange":     ("#6f42c1", "#f5f0ff"),
    "store_credit": ("#198754", "#f0fff4"),
    "escalate":     ("#6c757d", "#f8f9fa"),
    "inquiry":      ("#0d6efd", "#f0f5ff"),
    "complaint":    ("#fd7e14", "#fff8f0"),
}

URGENCY_COLORS = {
    "low": "#198754", "medium": "#ffc107", "high": "#fd7e14", "critical": "#dc3545",
}

URGENCY_ICONS = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}

EXAMPLE_EMAILS = {
    "Select an example...": "",
    "EN: Refund — damaged item with order ID": (
        "Hi, I would like to request a refund for my order MZ10003. "
        "The stroller arrived damaged and I am very disappointed. "
        "Please process this as soon as possible. Thank you."
    ),
    "AR: Refund request (Arabic)": (
        "مرحباً، أريد استرداد مبلغ طلبي رقم MZ10007. "
        "المنتج وصل تالفاً ولم يكن كما هو موضح في الموقع. "
        "أرجو المساعدة في أقرب وقت ممكن."
    ),
    "EN: Exchange request": (
        "Hello, I bought a car seat last week (order MZ10015) but it doesn't fit in my car. "
        "Can I exchange it for a smaller model? I am happy to pay the price difference."
    ),
    "AR: Missing item complaint": (
        "السلام عليكم، استلمت طلبي ولكن كان ناقصاً. "
        "المنتج الثاني لم يكن موجوداً في الصندوق. "
        "الطلب رقم MZ10022. أريد حلاً عاجلاً من فضلكم."
    ),
    "EN: Vague complaint (expect low confidence)": "I am not happy with my purchase. Please help me.",
    "EN: Out-of-scope — job application": (
        "Dear Mumzworld team, I am writing to apply for the position of Marketing Manager. "
        "I have 5 years of experience in e-commerce and would love to join your team."
    ),
    "EN: Medical/safety concern (critical)": (
        "My baby had an allergic reaction after using the baby wash I bought from your site. "
        "This is very urgent! Order MZ10031."
    ),
    "EN: Store credit follow-up": (
        "I returned my order two weeks ago and was told I would receive store credit. "
        "I have not received it yet. Please check order MZ10045."
    ),
}


@st.cache_resource
def get_agent():
    return TriageAgent(orders_csv="data/orders.csv")


col_left, col_right = st.columns([4, 6], gap="large")

with col_left:
    st.markdown('<div class="section-label">Email Input</div>', unsafe_allow_html=True)
    lang_filter = st.radio("Example language", ["All", "English", "Arabic"], horizontal=True, label_visibility="collapsed")
    filtered_examples = {
        k: v for k, v in EXAMPLE_EMAILS.items()
        if k == "Select an example..."
        or lang_filter == "All"
        or (lang_filter == "English" and k.startswith("EN:"))
        or (lang_filter == "Arabic" and k.startswith("AR:"))
    }
    example = st.selectbox("Example", list(filtered_examples.keys()), label_visibility="collapsed")
    default_text = filtered_examples.get(example, "")
    email_input = st.text_area(
        "Email",
        value=default_text,
        height=300,
        placeholder="Paste a customer email in English or Arabic...",
        label_visibility="collapsed",
    )
    st.caption("Supports English, Arabic, or mixed-language emails")
    triage_btn = st.button(
        "⚡ Triage Email", type="primary", use_container_width=True,
        disabled=not email_input.strip(),
    )

with col_right:
    if triage_btn and email_input.strip():
        with st.spinner("Analyzing email..."):
            try:
                result: TriageResult = get_agent().triage(email_input.strip())

                if result.requires_human:
                    st.markdown(
                        f'<div class="human-review-banner">'
                        f'⚠️ <strong>Requires Human Review</strong> — {result.uncertainty_reason}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                intent_color, intent_bg = INTENT_COLORS.get(result.intent, ("#555", "#f5f5f5"))
                urgency_color = URGENCY_COLORS.get(result.urgency, "#555")
                urgency_icon = URGENCY_ICONS.get(result.urgency, "")

                c1, c2 = st.columns(2)
                with c1:
                    st.markdown(
                        f'<div class="result-card" style="text-align:center;">'
                        f'<div class="section-label">Intent</div>'
                        f'<span class="intent-badge" style="background:{intent_bg};color:{intent_color};border:1px solid {intent_color}40;">'
                        f'{result.intent.replace("_", " ").upper()}</span></div>',
                        unsafe_allow_html=True,
                    )
                with c2:
                    st.markdown(
                        f'<div class="result-card" style="text-align:center;">'
                        f'<div class="section-label">Urgency</div>'
                        f'<span class="urgency-pill" style="background:{urgency_color}20;color:{urgency_color};border:1px solid {urgency_color}60;">'
                        f'{urgency_icon} {result.urgency.upper()}</span></div>',
                        unsafe_allow_html=True,
                    )

                conf_pct = int(result.confidence * 100)
                conf_color = (
                    "#198754" if result.confidence >= 0.8
                    else "#ffc107" if result.confidence >= 0.5
                    else "#dc3545"
                )
                st.markdown(
                    f'<div class="result-card">'
                    f'<div class="section-label">Confidence: {conf_pct}%</div>'
                    f'<div style="background:#eee;border-radius:6px;height:10px;overflow:hidden;">'
                    f'<div style="width:{conf_pct}%;height:100%;background:{conf_color};border-radius:6px;"></div>'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )

                if result.order_details and "error" not in result.order_details:
                    od = result.order_details
                    st.markdown(
                        f'<div class="order-card">'
                        f'<strong>📦 Order Found</strong><br>'
                        f'<strong>{od.get("order_id","")}</strong> · {od.get("product_name","")} · {od.get("amount_aed","")} AED<br>'
                        f'Status: <strong>{str(od.get("status","")).upper()}</strong> · {od.get("city","")}, {od.get("country","")} · {od.get("order_date","")}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                tab_summary, tab_reply = st.tabs(["📋 Summary", "💬 Suggested Reply"])

                with tab_summary:
                    en_col, ar_col = st.columns(2)
                    with en_col:
                        st.markdown('<div class="section-label">English</div>', unsafe_allow_html=True)
                        st.markdown(f'<div class="result-card">{result.summary_en}</div>', unsafe_allow_html=True)
                    with ar_col:
                        st.markdown('<div class="section-label">Arabic · عربي</div>', unsafe_allow_html=True)
                        st.markdown(f'<div class="result-card arabic-text">{result.summary_ar}</div>', unsafe_allow_html=True)

                with tab_reply:
                    en_col, ar_col = st.columns(2)
                    with en_col:
                        st.markdown('<div class="section-label">English Reply</div>', unsafe_allow_html=True)
                        st.text_area("en", value=result.suggested_reply_en, height=200, label_visibility="collapsed")
                    with ar_col:
                        st.markdown('<div class="section-label">Arabic Reply · الرد بالعربية</div>', unsafe_allow_html=True)
                        st.text_area("ar", value=result.suggested_reply_ar, height=200, label_visibility="collapsed")

                with st.expander("🔍 Reasoning"):
                    st.markdown(f"_{result.reasoning}_")
                    if result.order_id:
                        st.caption(f"Order ID detected: `{result.order_id}`")

            except TriageError as e:
                st.error(f"Triage failed: {e}")
            except Exception as e:
                st.error(f"Unexpected error: {e}")

    else:
        st.markdown(
            '<div class="placeholder-box">'
            '<div style="font-size:3rem;">📧</div>'
            '<div style="margin-top:1rem;font-size:1rem;">Paste an email and click Triage</div>'
            '</div>',
            unsafe_allow_html=True,
        )
