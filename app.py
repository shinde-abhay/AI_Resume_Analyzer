import re
import streamlit as st
from utils import extract_text_from_pdf
from backend import compute_ats_score, analyze_with_llm, improve_resume

@st.cache_data
def cached_ats(resume, jd):
    return compute_ats_score(resume, jd)

def render_md_to_html(text: str) -> str:
    """Convert **bold** markdown to <b> tags and escape stray HTML."""
    # Bold
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    # Italic (single asterisk)
    text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
    return text


def insight_list_html(items: list, dot_class: str, empty_msg: str = "None found.") -> str:
    """Build a self-contained card with insight rows."""
    if not items:
        return f'<div class="card"><div style="color:#44444E;font-size:13px;">{empty_msg}</div></div>'
    rows = "".join(
        f'<div class="insight-item">'
        f'<div class="insight-dot {dot_class}"></div>'
        f'<div>{render_md_to_html(item)}</div>'
        f'</div>'
        for item in items
    )
    return f'<div class="card">{rows}</div>'

# ── Page Config ──────────────────────────────────────────────────
st.set_page_config(
    page_title="ResumeIQ · ATS Analyzer",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;1,9..40,300&display=swap');

/* ── Root & Background ── */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    color: #E8E4DC;
}
.stApp {
    background: #0D0D0F;
    background-image:
        radial-gradient(ellipse 80% 50% at 20% -10%, rgba(255,165,50,0.07) 0%, transparent 60%),
        radial-gradient(ellipse 60% 40% at 80% 110%, rgba(255,100,50,0.06) 0%, transparent 60%);
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #111114 !important;
    border-right: 1px solid #1E1E24;
}
[data-testid="stSidebar"] .stTextInput input {
    background: #1A1A20 !important;
    border: 1px solid #2E2E38 !important;
    border-radius: 10px !important;
    color: #E8E4DC !important;
    font-family: 'DM Sans', sans-serif !important;
}
[data-testid="stSidebar"] .stTextInput input:focus {
    border-color: #FF8C42 !important;
    box-shadow: 0 0 0 3px rgba(255,140,66,0.15) !important;
}

/* ── Brand Header ── */
.brand-header {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 36px 0 28px 0;
}
.brand-icon {
    width: 48px;
    height: 48px;
    background: linear-gradient(135deg, #FF8C42 0%, #FF4E1A 100%);
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    box-shadow: 0 4px 20px rgba(255,140,66,0.35);
    flex-shrink: 0;
}
.brand-title {
    font-family: 'Syne', sans-serif;
    font-size: 28px;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.5px;
    line-height: 1;
}
.brand-sub {
    font-size: 12px;
    color: #6B6B78;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin-top: 3px;
    font-weight: 500;
}

/* ── Section labels ── */
.section-label {
    font-family: 'Syne', sans-serif;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #FF8C42;
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.section-label::after {
    content: '';
    flex: 1;
    height: 1px;
    background: linear-gradient(to right, #2A2A32, transparent);
}

/* ── Cards ── */
.card {
    background: #111114;
    border: 1px solid #1E1E24;
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 16px;
    transition: border-color 0.2s;
}
.card:hover { border-color: #2E2E3E; }

/* ── ATS Score ── */
.score-ring-wrap {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 32px 0 24px;
}
.score-value {
    font-family: 'Syne', sans-serif;
    font-size: 72px;
    font-weight: 800;
    line-height: 1;
    background: linear-gradient(135deg, #FF8C42 0%, #FFD166 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.score-label {
    font-size: 13px;
    color: #5A5A68;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-top: 6px;
    font-weight: 500;
}
.score-bar-bg {
    width: 100%;
    height: 6px;
    background: #1E1E24;
    border-radius: 99px;
    margin-top: 20px;
    overflow: hidden;
}
.score-bar-fill {
    height: 100%;
    border-radius: 99px;
    background: linear-gradient(to right, #FF4E1A, #FF8C42, #FFD166);
    transition: width 1s cubic-bezier(.22,.68,0,1.2);
}

/* ── List Items ── */
.insight-item {
    display: flex;
    gap: 12px;
    padding: 12px 0;
    border-bottom: 1px solid #1A1A20;
    align-items: flex-start;
    font-size: 14px;
    color: #C8C4BC;
    line-height: 1.55;
}
.insight-item:last-child { border-bottom: none; }
.insight-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    margin-top: 7px;
    flex-shrink: 0;
}
.dot-gap    { background: #FF4E1A; box-shadow: 0 0 6px rgba(255,78,26,0.5); }
.dot-fix    { background: #FF8C42; box-shadow: 0 0 6px rgba(255,140,66,0.5); }
.dot-q      { background: #FFD166; box-shadow: 0 0 6px rgba(255,209,102,0.5); }

/* ── Improved Resume ── */
.improved-text {
    background: #0D0D10;
    border: 1px solid #1E1E24;
    border-radius: 12px;
    padding: 28px 32px;
    font-size: 13.5px;
    line-height: 1.75;
    color: #C8C4BC;
    white-space: pre-wrap;
    font-family: 'DM Sans', sans-serif;
    max-height: 600px;
    overflow-y: auto;
}
.improved-text::-webkit-scrollbar { width: 4px; }
.improved-text::-webkit-scrollbar-thumb { background: #2E2E38; border-radius: 4px; }

/* ── Inputs ── */
[data-testid="stTextArea"] textarea {
    background: #111114 !important;
    border: 1px solid #1E1E24 !important;
    border-radius: 12px !important;
    color: #E8E4DC !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 14px !important;
    resize: vertical !important;
}
[data-testid="stTextArea"] textarea:focus {
    border-color: #FF8C42 !important;
    box-shadow: 0 0 0 3px rgba(255,140,66,0.12) !important;
}
[data-testid="stFileUploaderDropzone"] {
    background: #111114 !important;
    border: 1.5px dashed #2E2E38 !important;
    border-radius: 12px !important;
    transition: border-color 0.2s;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #FF8C42 !important;
}

/* ── Buttons ── */
.stButton > button {
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 14px !important;
    letter-spacing: 0.5px !important;
    border-radius: 12px !important;
    border: none !important;
    padding: 14px 28px !important;
    width: 100% !important;
    transition: all 0.2s ease !important;
}
.stButton:first-of-type > button {
    background: linear-gradient(135deg, #FF8C42 0%, #FF4E1A 100%) !important;
    color: #fff !important;
    box-shadow: 0 4px 20px rgba(255,78,26,0.3) !important;
}
.stButton:first-of-type > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 28px rgba(255,78,26,0.45) !important;
}
.stButton + .stButton > button {
    background: #1A1A20 !important;
    color: #E8E4DC !important;
    border: 1px solid #2E2E38 !important;
}
.stButton + .stButton > button:hover {
    background: #22222A !important;
    border-color: #FF8C42 !important;
    color: #FF8C42 !important;
}

/* ── Divider ── */
hr { border-color: #1A1A20 !important; margin: 28px 0 !important; }

/* ── Warnings / Alerts ── */
[data-testid="stAlert"] {
    background: #1A1210 !important;
    border: 1px solid #3A2010 !important;
    border-radius: 12px !important;
    color: #FF8C42 !important;
}

/* ── Spinner ── */
[data-testid="stSpinner"] { color: #FF8C42 !important; }

/* ── Status badge ── */
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(255,140,66,0.12);
    color: #FF8C42;
    padding: 4px 12px;
    border-radius: 99px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
    text-transform: uppercase;
    border: 1px solid rgba(255,140,66,0.25);
}
.pulse {
    width: 6px; height: 6px; border-radius: 50%;
    background: #FF8C42;
    animation: pulse 1.5s infinite;
}
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.3; }
}
</style>
""", unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="brand-header">
        <div class="brand-icon">⚡</div>
        <div>
            <div class="brand-title">ResumeIQ</div>
            <div class="brand-sub">ATS · Analyzer</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-label">Configuration</div>', unsafe_allow_html=True)
    groq_api_key = st.text_input("Groq API Key", type="password", placeholder="gsk_••••••••••••••••")
    linkedin = st.text_input("LinkedIn URL (optional)")
    github = st.text_input("GitHub URL (optional)")
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:12px; color:#44444E; line-height:1.6;">
        Your key is never stored and is only used during the active session.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div style="font-size:11px; color:#3A3A48; text-align:center; letter-spacing:0.5px;">
        Powered by Groq · LLaMA 3
    </div>
    """, unsafe_allow_html=True)


# ── Main Layout ───────────────────────────────────────────────────
col_left, col_right = st.columns([1, 1], gap="large")

with col_left:
    st.markdown('<div class="section-label">Resume</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Upload your PDF resume",
        type=["pdf"],
        label_visibility="collapsed",
    )
    if uploaded_file:
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:10px; margin-top:10px;">
            <span class="status-badge"><span class="pulse"></span>Loaded</span>
            <span style="font-size:13px; color:#5A5A68;">{uploaded_file.name}</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-label">Job Description</div>', unsafe_allow_html=True)
    job_description = st.text_area(
        "Paste the job description",
        height=240,
        placeholder="Paste the full job description here — include responsibilities, requirements, and preferred qualifications...",
        label_visibility="collapsed",
    )

with col_right:
    st.markdown('<div class="section-label">Actions</div>', unsafe_allow_html=True)

    analyze_btn = st.button("🔍  Analyze Resume")
    improve_btn = st.button(
        "✨  Improve Resume",
        disabled=("resume_text" not in st.session_state)
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div class="card">
        <div style="font-family:'Syne',sans-serif; font-size:13px; font-weight:700; color:#E8E4DC; margin-bottom:12px;">
            What this tool does
        </div>
        <div style="font-size:13px; color:#5A5A68; line-height:1.65;">
            <div style="margin-bottom:8px;">⚡ <b style="color:#9A9AA8">ATS Score</b> — keyword & relevance match against the job description</div>
            <div style="margin-bottom:8px;">🎯 <b style="color:#9A9AA8">Skill Gaps</b> — missing skills the employer is looking for</div>
            <div style="margin-bottom:8px;">🛠 <b style="color:#9A9AA8">Improvements</b> — actionable bullet-level rewrites</div>
            <div style="margin-bottom:8px;">🧠 <b style="color:#9A9AA8">Interview Prep</b> — likely questions based on your profile</div>
            <div>✨ <b style="color:#9A9AA8">Resume Rewrite</b> — a tailored version of your full resume</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ── Analyze ───────────────────────────────────────────────────────
if analyze_btn:
    if not uploaded_file or not job_description.strip() or not groq_api_key.strip():
        st.warning("Please upload a resume, paste a job description, and add your Groq API key.")
        st.stop()

    with st.spinner("Extracting resume text…"):
        resume_text = extract_text_from_pdf(uploaded_file)

    st.session_state["resume_text"] = resume_text
    st.session_state["job_description"] = job_description
    st.session_state["linkedin"] = linkedin
    st.session_state["github"] = github
    with st.spinner("Computing ATS score…"):
        ats_score = cached_ats(resume_text, job_description)

    with st.spinner("Analyzing with LLM…"):
        analysis = analyze_with_llm(resume_text, job_description, groq_api_key)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("---")

    # ── Results layout
    r1, r2, r3 = st.columns([1, 1.4, 1.4], gap="large")

    # ATS Score
    with r1:
        bar_width = min(max(ats_score, 0), 100)
        color = "#FF4E1A" if ats_score < 40 else "#FF8C42" if ats_score < 70 else "#4ADE80"
        st.markdown(f"""
        <div class="card" style="text-align:center;">
            <div style="font-family:'Syne',sans-serif; font-size:11px; font-weight:700;
                        letter-spacing:2px; text-transform:uppercase; color:#FF8C42; margin-bottom:20px;">
                ATS Score
            </div>
            <div class="score-value" style="background: linear-gradient(135deg, {color} 0%, #FFD166 100%);
                 -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip:text;">
                {ats_score}<span style="font-size:32px;">%</span>
            </div>
            <div class="score-label">Match Rate</div>
            <div class="score-bar-bg">
                <div class="score-bar-fill" style="width:{bar_width}%;
                     background: linear-gradient(to right, {color}, #FFD166);"></div>
            </div>
            <div style="margin-top:14px; font-size:12px; color:#5A5A68;">
                {"🔴 Low match — major gaps" if ats_score < 40
                 else "🟡 Moderate — refine keywords" if ats_score < 70
                 else "🟢 Strong match"}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Skill Gaps + Improvements
    with r2:
        st.markdown('<div class="section-label">Skill Gaps</div>', unsafe_allow_html=True)
        st.markdown(
            insight_list_html(analysis.get("skill_gaps", []), "dot-gap", "No major gaps detected."),
            unsafe_allow_html=True,
        )

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="section-label">Suggested Improvements</div>', unsafe_allow_html=True)
        st.markdown(
            insight_list_html(analysis.get("improvements", []), "dot-fix", "No improvements suggested."),
            unsafe_allow_html=True,
        )

    # Interview Questions
    with r3:
        st.markdown('<div class="section-label">Interview Questions</div>', unsafe_allow_html=True)
        st.markdown(
            insight_list_html(analysis.get("interview_questions", []), "dot-q", "None generated."),
            unsafe_allow_html=True,
        )


# ── Improve Resume ────────────────────────────────────────────────
if improve_btn and "resume_text" in st.session_state:
    with st.spinner("Rewriting your resume…"):
        try:
            improved = improve_resume(
                st.session_state["resume_text"],
                st.session_state["job_description"],
                groq_api_key,
            )
            st.session_state["improved_resume"] = improved
        except Exception as e:
            st.error(f"Failed to improve resume: {e}")
            st.stop()

# ── Display (outside or below) ─────────────────

if "improved_resume" in st.session_state:

    st.markdown('<div class="section-label">Improved Resume</div>', unsafe_allow_html=True)
    st.caption("⚠️ AI-generated suggestion — review before use")

    st.markdown(
    f'<div class="improved-text">{st.session_state["improved_resume"]}</div>',
    unsafe_allow_html=True
)
    from utils import generate_pdf

    if "improved_resume" in st.session_state:
        pdf_file = generate_pdf(
    st.session_state["improved_resume"],
    linkedin=st.session_state.get("linkedin", ""),
    github=st.session_state.get("github", "")
)

        with open(pdf_file, "rb") as f:
            st.download_button(
                label="⬇ Download Resume (PDF)",
                data=f,
                file_name="improved_resume.pdf",
                mime="application/pdf",
            )