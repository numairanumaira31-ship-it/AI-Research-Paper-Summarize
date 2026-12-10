from io import BytesIO
from pathlib import Path

import streamlit as st
from PyPDF2 import PdfReader
from PyPDF2.errors import PdfReadError

import auth
from utils import extract_text, summarize_document


ROOT = Path(__file__).resolve().parent
SAMPLE_PDF = ROOT / "assets" / "sample_research_paper.pdf"
MODEL_NAME = "t5-small"


@st.cache_resource
def load_summarizer():
    from transformers import pipeline

    return pipeline("summarization", model=MODEL_NAME, tokenizer=MODEL_NAME)


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
        :root { --ink:#f2f4ff; --muted:#a6acc5; --violet:#9b8cff; --cyan:#73e0d1; }
        html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
        .stApp {
            background:
              radial-gradient(ellipse at 82% 4%, rgba(87,76,180,.20), transparent 34%),
              radial-gradient(ellipse at 8% 35%, rgba(56,162,165,.10), transparent 27%),
              #0b0d17;
            color:var(--ink);
        }
        [data-testid="stHeader"] { background:rgba(11,13,23,.72); }
        [data-testid="stSidebar"] {
            background:linear-gradient(180deg,#121525,#10121d);
            border-right:1px solid rgba(255,255,255,.07);
        }
        .block-container { max-width:1160px; padding-top:2rem; padding-bottom:4rem; }
        h1,h2,h3 { font-family:'Manrope',sans-serif; letter-spacing:-.035em; color:#f5f5ff; }
        .brand { display:flex; align-items:center; gap:11px; font:800 18px Manrope,sans-serif; color:#f7f6ff; }
        .brand-mark {
            width:34px;height:34px;border-radius:11px;display:grid;place-items:center;
            color:#111321;background:linear-gradient(135deg,#9d8eff,#72e1d1);
            font-size:17px;box-shadow:0 6px 22px rgba(139,122,255,.24);
        }
        .eyebrow {
            color:#9d91ff;text-transform:uppercase;letter-spacing:.16em;
            font-weight:700;font-size:11px;margin:18px 0 10px;
        }
        .hero-title { font:800 clamp(38px,6vw,65px)/1.04 Manrope,sans-serif; letter-spacing:-.065em; margin:0; }
        .hero-title span {
            background:linear-gradient(90deg,#c5b9ff,#79e4d6);
            -webkit-background-clip:text;background-clip:text;color:transparent;
        }
        .hero-copy { color:#aab0c7;font-size:16px;line-height:1.75;max-width:650px;margin-top:18px; }
        .glass-card {
            background:linear-gradient(145deg,rgba(26,29,48,.94),rgba(17,19,32,.94));
            border:1px solid rgba(182,177,255,.13);border-radius:20px;
            padding:24px 26px;box-shadow:0 18px 55px rgba(0,0,0,.18);
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background:linear-gradient(145deg,rgba(26,29,48,.86),rgba(17,19,32,.86));
            border:1px solid rgba(182,177,255,.13);border-radius:20px;
        }
        .feature-card {
            min-height:125px;background:rgba(22,25,41,.78);border:1px solid rgba(255,255,255,.07);
            border-radius:16px;padding:19px;
        }
        .feature-number { color:#88e2d5;font:700 12px Manrope,sans-serif;letter-spacing:.1em; }
        .feature-title { color:#f0efff;font:700 16px Manrope,sans-serif;margin:12px 0 5px; }
        .feature-copy { color:#9da4bd;font-size:13px;line-height:1.55; }
        .status-pill {
            display:inline-flex;align-items:center;gap:8px;padding:8px 12px;border-radius:999px;
            background:rgba(121,225,209,.08);border:1px solid rgba(121,225,209,.18);
            color:#a4f0e2;font-size:11px;font-weight:700;letter-spacing:.09em;
        }
        .status-dot { height:7px;width:7px;border-radius:50%;background:#74dfcf;box-shadow:0 0 12px #74dfcf; }
        .stButton > button, .stDownloadButton > button {
            border-radius:11px;border:1px solid rgba(170,157,255,.3);
            background:linear-gradient(110deg,#8f7cf4,#6c70db);color:white;
            font-weight:700;min-height:44px;transition:transform .15s,filter .15s;
        }
        .stButton > button:hover, .stDownloadButton > button:hover { filter:brightness(1.12);transform:translateY(-1px); }
        .stTextInput input, .stTextArea textarea {
            background:#111422!important;border:1px solid rgba(255,255,255,.12)!important;
            border-radius:10px!important;color:#f5f4ff!important;
        }
        [data-testid="stFileUploader"] {
            background:rgba(17,20,34,.72);border:1px dashed rgba(159,145,255,.4);
            border-radius:15px;padding:12px;
        }
        [data-testid="stMetric"] {
            background:rgba(22,25,41,.76);border:1px solid rgba(255,255,255,.07);
            border-radius:15px;padding:15px 18px;
        }
        [data-testid="stMetricLabel"] { color:#a5abc1; }
        [data-testid="stMetricValue"] { color:#f0efff; }
        .small-note { color:#929ab4;font-size:12px;line-height:1.6; }
        hr { border-color:rgba(255,255,255,.08); }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand() -> None:
    st.markdown(
        '<div class="brand"><div class="brand-mark">S</div> ScholarFlow</div>',
        unsafe_allow_html=True,
    )


def render_auth_page() -> None:
    render_brand()
    st.markdown('<div class="eyebrow">AI research workspace</div>', unsafe_allow_html=True)
    st.markdown(
        '<h1 class="hero-title">Read smarter.<br><span>Research further.</span></h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="hero-copy">Turn dense academic papers into clear, useful insights. '
        'Upload a PDF, let AI map the key ideas, and keep your reading organized.</p>',
        unsafe_allow_html=True,
    )
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        st.markdown(
            """
            <div class="glass-card">
              <div class="status-pill"><span class="status-dot"></span> BUILT FOR DEEP READING</div>
              <h3 style="margin-top:22px">Your research, at a glance.</h3>
              <p class="small-note">Summarize complete papers, revisit your reading history,
              and spend more time on ideas that matter.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<br>", unsafe_allow_html=True)
        first, second = st.columns(2)
        with first:
            st.markdown(
                '<div class="feature-card"><div class="feature-number">01 / READ</div>'
                '<div class="feature-title">Full-paper context</div>'
                '<div class="feature-copy">Long PDFs are handled in manageable sections.</div></div>',
                unsafe_allow_html=True,
            )
        with second:
            st.markdown(
                '<div class="feature-card"><div class="feature-number">02 / REMEMBER</div>'
                '<div class="feature-title">Your own library</div>'
                '<div class="feature-copy">Saved summaries stay attached to your account.</div></div>',
                unsafe_allow_html=True,
            )
    with right:
        with st.container(border=True):
            login_tab, signup_tab = st.tabs(["Welcome back", "Create account"])
            with login_tab:
                with st.form("login_form"):
                    email = st.text_input("Email", placeholder="you@university.edu")
                    password = st.text_input("Password", type="password")
                    submitted = st.form_submit_button("Sign in", use_container_width=True)
                if submitted:
                    user = auth.authenticate_user(email, password)
                    if user is None:
                        st.error("Those sign-in details did not match an account.")
                    else:
                        st.session_state["user"] = user
                        st.rerun()
            with signup_tab:
                with st.form("signup_form"):
                    display_name = st.text_input("Your name", placeholder="Alex Morgan")
                    email = st.text_input("Email address", placeholder="you@university.edu")
                    password = st.text_input("Create password", type="password")
                    confirm_password = st.text_input("Confirm password", type="password")
                    submitted = st.form_submit_button(
                        "Create my account", use_container_width=True
                    )
                if submitted:
                    if password != confirm_password:
                        st.error("The passwords do not match.")
                    else:
                        try:
                            st.session_state["user"] = auth.register_user(
                                display_name, email, password
                            )
                        except ValueError as error:
                            st.error(str(error))
                        else:
                            st.success("Your account is ready.")
                            st.rerun()
    st.markdown(
        '<p class="small-note" style="text-align:center;margin-top:30px">'
        "Local accounts and summaries are stored on this computer.</p>",
        unsafe_allow_html=True,
    )


def render_sidebar(user: dict) -> str:
    with st.sidebar:
        render_brand()
        st.markdown("<br>", unsafe_allow_html=True)
        st.caption("SIGNED IN AS")
        st.markdown(f"**{user['display_name']}**")
        st.caption(user["email"])
        page = st.radio("WORKSPACE", ["Summarize", "My library", "Account"])
        st.markdown("---")
        if st.button("Sign out", use_container_width=True):
            st.session_state.pop("user", None)
            st.session_state.pop("last_summary", None)
            st.rerun()
        st.markdown(
            '<p class="small-note" style="margin-top:24px">AI summaries are a '
            "starting point. Verify important findings in the original paper.</p>",
            unsafe_allow_html=True,
        )
    return page


def render_dashboard(user: dict) -> None:
    render_brand()
    st.markdown('<div class="eyebrow">Your AI reading desk</div>', unsafe_allow_html=True)
    st.markdown(
        '<h1 class="hero-title">Make room for<br><span>the big ideas.</span></h1>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="hero-copy">Drop in a research paper and get a thoughtful, '
        "whole-document summary in minutes.</p>",
        unsafe_allow_html=True,
    )
    st.markdown("<br>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("### Start with a paper")
        st.markdown(
            '<p class="small-note">PDF only · Up to 100 MB · Selectable text required</p>',
            unsafe_allow_html=True,
        )
        uploaded_file = st.file_uploader(
            "Choose a research paper PDF",
            type=["pdf"],
            max_upload_size=100,
            key="paper_upload",
        )
        demo_col, download_col = st.columns([1, 1])
        with demo_col:
            use_sample = st.checkbox("Use the included sample paper instead")
        with download_col:
            if SAMPLE_PDF.exists():
                st.download_button(
                    "Download sample PDF",
                    data=SAMPLE_PDF.read_bytes(),
                    file_name="sample_research_paper.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

    if use_sample:
        pdf_bytes = SAMPLE_PDF.read_bytes()
        filename = "sample_research_paper.pdf"
    elif uploaded_file is not None:
        pdf_bytes = uploaded_file.getvalue()
        filename = uploaded_file.name
    else:
        return

    try:
        paper_text = extract_text(BytesIO(pdf_bytes))
    except PdfReadError as error:
        st.error(f"This PDF could not be opened: {error}")
        return

    if not paper_text.strip():
        st.warning(
            "No selectable text was found. Scanned PDFs need OCR, which is not "
            "included in this version."
        )
        return

    word_count = len(paper_text.split())
    page_count = len(PdfReader(BytesIO(pdf_bytes)).pages)
    st.markdown("<br>", unsafe_allow_html=True)
    metric_a, metric_b, metric_c = st.columns(3)
    metric_a.metric("Document", filename[:28] + ("..." if len(filename) > 28 else ""))
    metric_b.metric("Pages", f"{page_count:,}")
    metric_c.metric("Words detected", f"{word_count:,}")

    with st.expander("Preview extracted text"):
        st.text(paper_text[:5_000])
        if len(paper_text) > 5_000:
            st.caption("Preview limited to the first 5,000 characters.")

    if st.button("Generate AI summary", type="primary", use_container_width=True):
        try:
            with st.spinner(
                "Loading T5-small. The first run downloads the model and may take a while..."
            ):
                summarizer = load_summarizer()
        except ImportError:
            st.error(
                "AI model packages are not installed yet. Run "
                "`pip install -r requirements.txt` in the project environment."
            )
            return

        progress = st.progress(0.0, text="Preparing the paper...")
        summary = summarize_document(
            paper_text,
            summarizer,
            on_progress=lambda fraction, message: progress.progress(
                fraction, text=message
            ),
        )
        progress.empty()
        auth.save_summary(int(user["id"]), filename, word_count, summary)
        st.session_state["last_summary"] = {
            "filename": filename,
            "summary": summary,
            "word_count": word_count,
        }

    last_summary = st.session_state.get("last_summary")
    if last_summary and last_summary["filename"] == filename:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(
            '<div class="status-pill"><span class="status-dot"></span> '
            "AI SUMMARY READY</div>",
            unsafe_allow_html=True,
        )
        st.markdown("## The essential takeaways")
        st.markdown(last_summary["summary"])
        st.download_button(
            "Download summary",
            data=last_summary["summary"],
            file_name=f"{Path(filename).stem}_summary.txt",
            mime="text/plain",
        )


def render_library(user: dict) -> None:
    render_brand()
    st.markdown('<div class="eyebrow">Your reading history</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="hero-title">My <span>library.</span></h1>', unsafe_allow_html=True)
    summaries = auth.get_user_summaries(int(user["id"]))
    if not summaries:
        st.info("Your saved summaries will show up here after your first paper.")
        return
    st.caption(f"{len(summaries)} saved paper summaries")
    for item in summaries:
        with st.expander(
            f"{item['filename']}  ·  {item['word_count']:,} words  ·  {item['created_at']}"
        ):
            st.markdown(item["summary"])
            st.download_button(
                "Download summary",
                data=item["summary"],
                file_name=f"{Path(item['filename']).stem}_summary.txt",
                mime="text/plain",
                key=f"download_{item['id']}",
            )


def render_account(user: dict) -> None:
    render_brand()
    st.markdown('<div class="eyebrow">Profile and privacy</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="hero-title">Your <span>account.</span></h1>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("### Account details")
        st.write(f"**Name:** {user['display_name']}")
        st.write(f"**Email:** {user['email']}")
        st.markdown(
            "Passwords are stored as salted, one-way hashes. Uploaded PDF contents "
            "are processed for the current session and are not saved to the database. "
            "Only generated summaries and document names are saved in your local library."
        )
        st.caption(
            "This local app is intended for personal or classroom use, not as a "
            "production identity service."
        )


def main() -> None:
    st.set_page_config(
        page_title="ScholarFlow | AI Paper Summarizer",
        page_icon="S",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_styles()
    auth.initialize_database()

    user = st.session_state.get("user")
    if user is None:
        render_auth_page()
        return

    page = render_sidebar(user)
    if page == "Summarize":
        render_dashboard(user)
    elif page == "My library":
        render_library(user)
    else:
        render_account(user)


if __name__ == "__main__":
    main()
