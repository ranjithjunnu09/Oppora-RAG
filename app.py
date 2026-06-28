import streamlit as st
import sys
import os
import re

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import generate_email
from config import ANTHROPIC_MODEL, EMBEDDING_MODEL
from database import register_user, login_user, log_generation


# =====================================================
# POST-PROCESSING HELPERS
# =====================================================

def _capitalize_subject(text: str) -> str:
    """Ensure the Subject line always starts with a capital letter."""
    def _cap(m):
        prefix = m.group(1)
        rest   = m.group(2)
        return prefix + rest[0].upper() + rest[1:] if rest else prefix
    return re.sub(r'(Subject:\s*)(.+)', _cap, text, count=1)

def _remove_em_dashes(text: str) -> str:
    """Replace em dashes with a comma so emails read human-written."""
    text = re.sub(r'\s*\u2014\s*', ', ', text)
    text = text.replace('\u2014', ', ')
    return text

# ─── Page Config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Oppora · AI Outreach",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
#MainMenu, footer, header { visibility: hidden; }

.stApp { background-color: #10121f; }

[data-testid="stSidebar"] {
    background-color: #111320;
    border-right: 1px solid #1e2135;
}
[data-testid="stSidebar"] * { color: #c8ccdb !important; }
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stSlider label {
    color: #7b82a0 !important;
    font-size: 0.72rem !important;
    font-weight: 500 !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: #1a1e30 !important;
    border: 1px solid #252840 !important;
    border-radius: 8px !important;
    color: #d6daf0 !important;
    font-size: 0.85rem !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div:focus-within {
    border-color: #5b5ef4 !important;
    box-shadow: 0 0 0 2px rgba(91, 94, 244, 0.2) !important;
}
[data-testid="stSidebar"] .stSlider > div > div > div > div {
    background: linear-gradient(90deg, #5b5ef4, #9b8ef4) !important;
}

[data-testid="stMain"] {
    background-color: #10121f;
    padding-top: 1.5rem !important;
}
[data-testid="block-container"] {
    padding-left: 2.5rem;
    padding-right: 2.5rem;
    max-width: 1200px;
}

/* ── Auth Card ── */
.auth-wrapper {
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 80vh;
}
.auth-card {
    background: #111320;
    border: 1px solid #1e2135;
    border-radius: 16px;
    padding: 2.5rem 2rem;
    width: 100%;
    max-width: 420px;
}
.auth-logo {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 2rem;
    justify-content: center;
}
.auth-logo-mark {
    width: 36px;
    height: 36px;
    background: linear-gradient(135deg, #5b5ef4 0%, #9b8ef4 100%);
    border-radius: 9px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    color: white;
    font-weight: 700;
    box-shadow: 0 4px 12px rgba(91, 94, 244, 0.35);
}
.auth-title {
    font-size: 1.4rem;
    font-weight: 700;
    color: #e8eaf6;
    text-align: center;
    margin-bottom: 0.3rem;
}
.auth-subtitle {
    font-size: 0.82rem;
    color: #4e5370;
    text-align: center;
    margin-bottom: 1.8rem;
}

/* ── Input fields ── */
[data-testid="stTextInput"] input {
    background-color: #252838 !important;
    border: 1px solid #3a3f5c !important;
    border-radius: 10px !important;
    color: #f0f2ff !important;
    caret-color: #f0f2ff !important;
    font-size: 0.88rem !important;
    font-family: 'Inter', sans-serif !important;
    padding: 0.65rem 1rem !important;
    transition: border-color 0.2s ease !important;
}
[data-testid="stTextInput"] input:focus {
    border-color: #7b7ef4 !important;
    box-shadow: 0 0 0 3px rgba(91, 94, 244, 0.2) !important;
    outline: none !important;
    background-color: #2c2f47 !important;
}
[data-testid="stTextInput"] input::placeholder {
    color: #6b7099 !important;
}
[data-testid="stTextInput"] label {
    color: #b0b5cc !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.03em;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #5b5ef4 0%, #7c6af4 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.7rem 2rem !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    font-family: 'Inter', sans-serif !important;
    width: 100% !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 16px rgba(91, 94, 244, 0.3) !important;
}
.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 24px rgba(91, 94, 244, 0.45) !important;
}

/* ── Logo bar ── */
.logo-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 2.5rem;
}
.logo-mark {
    width: 34px;
    height: 34px;
    background: linear-gradient(135deg, #5b5ef4 0%, #9b8ef4 100%);
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    color: white;
    font-weight: 700;
    box-shadow: 0 4px 12px rgba(91, 94, 244, 0.35);
}
.logo-text { font-size: 1.1rem; font-weight: 700; color: #e8eaf6; letter-spacing: -0.01em; }
.logo-badge {
    font-size: 0.65rem;
    font-weight: 600;
    color: #5b5ef4;
    background: rgba(91, 94, 244, 0.12);
    padding: 2px 8px;
    border-radius: 20px;
    border: 1px solid rgba(91, 94, 244, 0.25);
    letter-spacing: 0.04em;
    text-transform: uppercase;
}

/* ── User badge top right ── */
.user-badge {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    background: rgba(91, 94, 244, 0.1);
    border: 1px solid rgba(91, 94, 244, 0.2);
    border-radius: 20px;
    padding: 4px 12px 4px 8px;
    font-size: 0.78rem;
    color: #9b8ef4;
    font-weight: 500;
}
.user-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #34d399;
    box-shadow: 0 0 5px rgba(52,211,153,0.6);
}

/* ── Section heading ── */
.section-title {
    font-size: 0.72rem;
    font-weight: 600;
    color: #4e5370;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 0.6rem;
}

/* ── Text area ── */
[data-testid="stTextArea"] textarea {
    background-color: #252838 !important;
    border: 1px solid #3a3f5c !important;
    border-radius: 12px !important;
    color: #f0f2ff !important;
    caret-color: #f0f2ff !important;
    font-size: 0.9rem !important;
    font-family: 'Inter', sans-serif !important;
    resize: none !important;
    padding: 1rem 1.1rem !important;
    line-height: 1.6 !important;
    transition: border-color 0.2s ease !important;
}
[data-testid="stTextArea"] textarea:focus {
    border-color: #7b7ef4 !important;
    box-shadow: 0 0 0 3px rgba(91, 94, 244, 0.2) !important;
    outline: none !important;
    background-color: #2c2f47 !important;
}
[data-testid="stTextArea"] textarea::placeholder { color: #6b7099 !important; }
[data-testid="stTextArea"] label {
    color: #b0b5cc !important;
    font-size: 0.78rem !important;
    font-weight: 500 !important;
    letter-spacing: 0.03em;
}

/* ── Result card ── */
.result-header { display: flex; align-items: center; gap: 8px; margin-bottom: 1rem; }
.result-dot {
    width: 8px; height: 8px; border-radius: 50%;
    background: linear-gradient(135deg, #5b5ef4, #9b8ef4);
    box-shadow: 0 0 6px rgba(91, 94, 244, 0.6);
}
.result-label { font-size: 0.78rem; font-weight: 600; color: #7b82a0; text-transform: uppercase; letter-spacing: 0.1em; }

/* ── Meta pills ── */
.meta-pill {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    margin-right: 5px;
    margin-bottom: 6px;
}
.pill-type  { background: rgba(91,94,244,0.15);  color: #8b8ef4; border: 1px solid rgba(91,94,244,0.25); }
.pill-tone  { background: rgba(155,142,244,0.15); color: #b09ef4; border: 1px solid rgba(155,142,244,0.25); }
.pill-score { background: rgba(52,211,153,0.12);  color: #34d399; border: 1px solid rgba(52,211,153,0.25); }

/* ── Expander ── */
[data-testid="stExpander"] {
    background-color: #111320 !important;
    border: 1px solid #1a1e30 !important;
    border-radius: 10px !important;
    margin-bottom: 0.6rem !important;
}
[data-testid="stExpander"] summary {
    color: #9498b5 !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    padding: 0.75rem 1rem !important;
}

/* ── Divider ── */
.divider { border: none; border-top: 1px solid #1a1e30; margin: 1.5rem 0; }

/* ── Sidebar ── */
.sidebar-sep { border: none; border-top: 1px solid #1e2135; margin: 1rem 0; }
.sidebar-section-label {
    font-size: 0.65rem;
    font-weight: 700;
    color: #3a3f5c;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin-bottom: 0.8rem;
}

.stAlert { border-radius: 10px !important; font-size: 0.85rem !important; }
</style>
""", unsafe_allow_html=True)


# =====================================================
# SESSION STATE INIT
# =====================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "auth_mode" not in st.session_state:
    st.session_state.auth_mode = "login"  # "login" or "register"


# =====================================================
# AUTH SCREEN
# =====================================================

if not st.session_state.logged_in:

    col1, col2, col3 = st.columns([1, 1.2, 1])

    with col2:
        st.markdown("<div style='height:5vh'></div>", unsafe_allow_html=True)

        # Logo
        st.markdown("""
        <div style="display:flex;align-items:center;gap:10px;justify-content:center;margin-bottom:2rem;">
            <div style="width:38px;height:38px;background:linear-gradient(135deg,#5b5ef4,#9b8ef4);border-radius:10px;
                display:flex;align-items:center;justify-content:center;font-size:1.1rem;color:white;font-weight:700;
                box-shadow:0 4px 14px rgba(91,94,244,0.4);">✦</div>
            <span style="font-size:1.3rem;font-weight:700;color:#e8eaf6;letter-spacing:-0.02em;">Oppora</span>
        </div>
        """, unsafe_allow_html=True)

        # Toggle tabs
        tab_login, tab_register = st.tabs(["Login", "Create Account"])

        # ── LOGIN TAB ──
        with tab_login:
            st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
            login_username = st.text_input("Username", key="login_user", placeholder="Enter your username")
            login_password = st.text_input("Password", type="password", key="login_pass", placeholder="Enter your password")
            st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)

            if st.button("Login →", key="btn_login"):
                if not login_username.strip() or not login_password.strip():
                    st.error("Please enter both username and password.")
                else:
                    success, msg = login_user(login_username.strip(), login_password.strip())
                    if success:
                        st.session_state.logged_in = True
                        st.session_state.username = login_username.strip().lower()
                        st.rerun()
                    else:
                        st.error(msg)

        # ── REGISTER TAB ──
        with tab_register:
            st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
            reg_username = st.text_input("Choose a Username", key="reg_user", placeholder="e.g. sarah")
            reg_password = st.text_input("Choose a Password", type="password", key="reg_pass", placeholder="Min 6 characters")
            reg_password2 = st.text_input("Confirm Password", type="password", key="reg_pass2", placeholder="Repeat password")
            st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)

            if st.button("Create Account →", key="btn_register"):
                if not reg_username.strip() or not reg_password.strip():
                    st.error("Please fill in all fields.")
                elif len(reg_password.strip()) < 6:
                    st.error("Password must be at least 6 characters.")
                elif reg_password != reg_password2:
                    st.error("Passwords do not match.")
                else:
                    success, msg = register_user(reg_username.strip(), reg_password.strip())
                    if success:
                        st.success(f"Account created! You can now log in as **{reg_username.strip().lower()}**.")
                    else:
                        st.error(msg)

    st.stop()


# =====================================================
# MAIN APP (only shown after login)
# =====================================================

# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div style="padding: 1.2rem 0 0.5rem 0;">
        <div style="display:flex;align-items:center;gap:9px;margin-bottom:0.8rem;">
            <div style="width:28px;height:28px;background:linear-gradient(135deg,#5b5ef4,#9b8ef4);border-radius:7px;
                display:flex;align-items:center;justify-content:center;font-size:0.8rem;color:white;font-weight:700;">✦</div>
            <span style="font-weight:700;font-size:0.95rem;color:#e8eaf6;">Oppora AI</span>
        </div>
        <div style="display:inline-flex;align-items:center;gap:7px;background:rgba(52,211,153,0.08);
            border:1px solid rgba(52,211,153,0.2);border-radius:20px;padding:3px 10px 3px 8px;margin-bottom:1rem;">
            <div style="width:6px;height:6px;border-radius:50%;background:#34d399;box-shadow:0 0 5px rgba(52,211,153,0.6);"></div>
            <span style="font-size:0.73rem;color:#34d399;font-weight:500;">{st.session_state.username}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section-label">Infrastructure</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div style="background:#1a1e30;border:1px solid #252840;border-radius:10px;padding:0.9rem 1rem;margin-bottom:1rem;">
        <div style="font-size:0.7rem;color:#4e5370;font-weight:600;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:0.6rem;">System</div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
            <span style="font-size:0.75rem;color:#6a6f8c;">LLM</span>
            <span style="font-size:0.75rem;color:#c8ccdb;font-weight:500;">{ANTHROPIC_MODEL}</span>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
            <span style="font-size:0.75rem;color:#6a6f8c;">Embeddings</span>
            <span style="font-size:0.75rem;color:#c8ccdb;font-weight:500;">e5-large-v2</span>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:0.75rem;color:#6a6f8c;">Vector DB</span>
            <span style="font-size:0.75rem;color:#34d399;font-weight:500;">● Qdrant</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<hr class="sidebar-sep">', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-section-label">Campaign Filters</div>', unsafe_allow_html=True)

    email_type = st.selectbox(
        "Outreach Type",
        options=["Any", "cold_email", "followup_1", "followup_2", "followup_3_breakup", "linkedin"],
    )
    industry = st.selectbox(
        "Target Industry",
        options=["Any", "SaaS / Tech", "Fintech / Payments / Banking"],
    )
    tone = st.selectbox(
        "Tone",
        options=["Any", "consultative", "direct", "friendly", "technical", "founder_to_founder", "professional", "startup", "executive"],
    )

    st.markdown('<hr class="sidebar-sep">', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-section-label">Retrieval</div>', unsafe_allow_html=True)
    top_k = st.slider("Top-K examples", min_value=1, max_value=8, value=3)

    st.markdown("""
    <div style="background:rgba(91,94,244,0.08);border:1px solid rgba(91,94,244,0.18);border-radius:9px;
        padding:0.8rem 0.9rem;margin-top:1.2rem;">
        <div style="font-size:0.72rem;color:#7b7ef4;font-weight:600;margin-bottom:0.3rem;">💡 How it works</div>
        <div style="font-size:0.72rem;color:#5a5f80;line-height:1.5;">Filters narrow the Qdrant vector search to exact email type & industry before semantic ranking.</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<hr class="sidebar-sep">', unsafe_allow_html=True)

    # Logout button
    if st.button("Logout", key="btn_logout"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()


# ─── Main Layout ─────────────────────────────────────────────────────────────
st.markdown("""
<div class="logo-bar">
    <div class="logo-mark">✦</div>
    <span class="logo-text">Oppora</span>
    <span class="logo-badge">RAG · Production</span>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div style="margin-bottom:2rem;">
    <h1 style="font-size:2rem;font-weight:700;color:#e8eaf6;letter-spacing:-0.03em;margin:0 0 0.4rem 0;line-height:1.2;">
        AI Sales Outreach Generator
    </h1>
    <p style="font-size:0.9rem;color:#4e5370;margin:0;font-weight:400;">
        Retrieve semantically-matched email templates from your vector database and generate production-ready outreach copy using Claude.
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="section-title">Describe your outreach</div>', unsafe_allow_html=True)
query = st.text_area(
    label=" ",
    placeholder="e.g. A consultative cold email for a VP of Sales at a mid-stage SaaS company about reducing enterprise sales cycles through stakeholder mapping.",
    height=110,
    label_visibility="collapsed"
)

st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

col_btn, col_spacer = st.columns([1, 3])
with col_btn:
    generate = st.button("✦  Generate Email", use_container_width=True)


# ─── Results ─────────────────────────────────────────────────────────────────
if generate:
    if not query.strip():
        st.warning("Please describe the outreach email you want to generate.")
    else:
        with st.spinner("Querying vector database & generating email…"):
            try:
                generated_email, retrieved_docs = generate_email(
                    user_request=query,
                    top_k=top_k,
                    email_type=email_type,
                    industry=industry,
                    tone=tone,
                    verbose=False
                )

                # ── Post-processing ──
                generated_email = _capitalize_subject(generated_email)
                generated_email = _remove_em_dashes(generated_email)

                # ── Log to PostgreSQL ──
                log_generation(
                    username=st.session_state.username,
                    query=query,
                    generated_email=generated_email,
                    email_type=email_type,
                    industry=industry,
                    tone=tone
                )

                st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)
                st.markdown('<hr class="divider">', unsafe_allow_html=True)

                col_email, col_sources = st.columns([11, 9], gap="large")

                # ── Left: Generated email ──
                with col_email:
                    st.markdown("""
                    <div class="result-header">
                        <div class="result-dot"></div>
                        <span class="result-label">Generated Outreach</span>
                    </div>
                    """, unsafe_allow_html=True)

                    st.text_area(
                        "Copy / Edit Email",
                        value=generated_email,
                        height=400,
                        label_visibility="collapsed"
                    )

                    body_text = generated_email.replace("Subject:", "").replace("Email:", "")
                    wc = len(body_text.split())
                    char_c = len(body_text.strip())
                    st.markdown(f"""
                    <div style="display:flex;gap:16px;margin-top:0.5rem;">
                        <span style="font-size:0.72rem;color:#4e5370;">
                            <span style="color:#7b82a0;font-weight:600;">{wc}</span> words
                        </span>
                        <span style="font-size:0.72rem;color:#4e5370;">
                            <span style="color:#7b82a0;font-weight:600;">{char_c}</span> characters
                        </span>
                    </div>
                    """, unsafe_allow_html=True)

                # ── Right: RAG source chunks ──
                with col_sources:
                    st.markdown("""
                    <div class="result-header">
                        <div class="result-dot" style="background:linear-gradient(135deg,#34d399,#22c55e);box-shadow:0 0 6px rgba(52,211,153,0.5);"></div>
                        <span class="result-label">Retrieved Source Examples</span>
                    </div>
                    """, unsafe_allow_html=True)

                    for idx, doc in enumerate(retrieved_docs, 1):
                        score_pct = int(doc['score'] * 100)
                        label = f"#{idx} · {doc['email_type'].replace('_', ' ').title()} · {doc['industry']}"
                        with st.expander(label, expanded=(idx == 1)):
                            st.markdown(f"""
                            <div style="margin-bottom:0.7rem;">
                                <span class="meta-pill pill-score">↑ {score_pct}% match</span>
                                <span class="meta-pill pill-type">{doc['email_type'].replace('_',' ')}</span>
                                <span class="meta-pill pill-tone">{doc['tone']}</span>
                            </div>
                            """, unsafe_allow_html=True)

                            if doc.get("subject"):
                                st.markdown(f"""
                                <div style="font-size:0.72rem;color:#4e5370;font-weight:600;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:0.3rem;">Subject</div>
                                <div style="font-size:0.82rem;color:#9498b5;font-style:italic;margin-bottom:0.8rem;padding:0.5rem 0.7rem;
                                    background:#0f1122;border-radius:7px;border:1px solid #1a1e30;">{doc['subject']}</div>
                                """, unsafe_allow_html=True)

                            st.markdown("""
                            <div style="font-size:0.72rem;color:#4e5370;font-weight:600;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:0.3rem;">Body</div>
                            """, unsafe_allow_html=True)

                            body_clean = (doc['body']
                                .replace("<p>", "").replace("</p>", "\n")
                                .replace("<br>", "\n").replace("<br/>", "\n")
                                .replace("—", "—").strip())
                            st.code(body_clean, language="text")

            except Exception as e:
                st.error(f"**Generation Error:** {e}")