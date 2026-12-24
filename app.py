"""StudyLens – AI-Powered Study Assistant (Full RAG, Notes, Quiz & Progress App)."""

import html
import os
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st

from src.pdf_parser import extract_text_from_pdf
from src.chunker import chunk_pages
from src.embeddings import EmbeddingModel
from src.vector_store import FAISSStore
from src.rag_engine import GeminiStudyClient, DEFAULT_GEMINI_MODEL
from src.study_tools import generate_notes, explain_topic, generate_quiz
from src.offline_tools import (
    offline_answer_question,
    offline_explain_topic,
    offline_generate_notes,
    offline_generate_quiz,
)
from src.progress_tracker import ProgressTracker
from src.styles import CUSTOM_CSS

load_dotenv()

PROGRESS_FILE = Path("data/progress.json")

NAV_ITEMS = [
    ("ask", "Ask"),
    ("notes", "Notes"),
    ("quiz", "Quiz"),
    ("progress", "Progress"),
    ("pdf", "Document"),
]

st.set_page_config(
    page_title="StudyLens — Study Assistant",
    page_icon="S",
    layout="wide",
    initial_sidebar_state="auto",
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading embedding model...")
def get_embedding_model() -> EmbeddingModel:
    """Cache the embedding model across Streamlit reruns."""
    return EmbeddingModel()


def get_gemini_client(api_key: str, model_name: str) -> GeminiStudyClient | None:
    if not api_key.strip():
        return None
    return GeminiStudyClient(api_key=api_key.strip(), model=model_name)


def save_api_key_to_env(key: str, env_path: Path = Path(".env")) -> None:
    """Persist GEMINI_API_KEY to local .env so the user doesn't have to re-enter it."""
    cleaned = key.strip()
    lines: list[str] = []
    if env_path.exists():
        lines = [
            ln
            for ln in env_path.read_text(encoding="utf-8").splitlines()
            if not ln.startswith("GEMINI_API_KEY=")
        ]
    lines.append(f"GEMINI_API_KEY={cleaned}")
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# --- Session State Initialization ---
if "tracker" not in st.session_state:
    st.session_state.tracker = ProgressTracker(storage_path=PROGRESS_FILE)
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "quiz_questions" not in st.session_state:
    st.session_state.quiz_questions = []
if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False
if "active_view" not in st.session_state:
    st.session_state.active_view = "ask"


# --- Sidebar (Workspace Settings) ---
with st.sidebar:
    st.markdown(
        '<div style="font-family:Newsreader,serif;font-size:1.35rem;font-weight:600;margin-bottom:2px;">StudyLens</div>'
        '<div style="font-size:0.8rem;color:#5C5C58;margin-bottom:14px;">Workspace & Model Settings</div>',
        unsafe_allow_html=True,
    )

    st.markdown("**AI Mode**")
    default_key = os.getenv("GEMINI_API_KEY", "")
    api_key = st.text_input(
        "Gemini API Key (Optional)",
        value=default_key,
        type="password",
        placeholder="Leave blank for Free Offline Mode",
        help="Works offline without a key. Add a free Gemini key for full AI synthesis.",
    )
    if api_key.strip():
        st.caption("Gemini AI Mode active")
        if api_key.strip() != default_key and st.button(
            "Save Key for Next Time", use_container_width=True
        ):
            save_api_key_to_env(api_key)
            st.toast("Saved key to .env")
        model_choice = st.selectbox(
            "Model",
            options=["gemini-2.5-flash", "gemini-2.5-pro"],
            index=0,
        )
    else:
        st.caption("Free Offline Mode active (no API key required)")
        model_choice = DEFAULT_GEMINI_MODEL

    with st.expander("How to get a free Gemini API key"):
        st.markdown(
            """
            1. Open **[Google AI Studio](https://aistudio.google.com/apikey)** and sign in with Google.
            2. Click **Create API key** (free tier).
            3. Copy the key (`AIza...`) and paste it above.
            """
        )

    st.divider()
    st.markdown("**Retrieval Settings**")
    chunk_size = st.slider("Chunk size (words)", 100, 500, 250, step=50)
    chunk_overlap = st.slider("Chunk overlap (words)", 0, 150, 50, step=10)
    top_k = st.slider("Top-K sources", 1, 8, 4)


# --- Top Editorial Bar ---
gemini_client = get_gemini_client(api_key, model_choice or DEFAULT_GEMINI_MODEL)
pdf_result = st.session_state.get("pdf_result")

mode_label = "Gemini AI" if gemini_client is not None else "Offline Mode"
mode_dot_cls = "sl-pill-dot ai" if gemini_client is not None else "sl-pill-dot"
doc_pill = (
    f'<span class="sl-pill">{html.escape(pdf_result.filename)}</span>'
    if pdf_result is not None
    else '<span class="sl-pill">No document loaded</span>'
)

st.markdown(
    f"""
    <div class="sl-topbar">
        <div class="sl-brand">
            <span class="sl-wordmark">StudyLens</span>
            <span class="sl-tagline">Grounded reading, notes, and active recall</span>
        </div>
        <div class="sl-status-group">
            {doc_pill}
            <span class="sl-pill"><span class="{mode_dot_cls}"></span>{mode_label}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --- PDF Uploader (Collapsed once loaded so workspace stays clean on mobile/desktop) ---
if pdf_result is None:
    uploaded_file = st.file_uploader(
        "Upload study material (PDF)",
        type=["pdf"],
        help="Upload any text-based PDF document.",
    )
else:
    with st.expander("Change or upload another PDF", expanded=False):
        uploaded_file = st.file_uploader(
            "Upload new PDF",
            type=["pdf"],
            help="Upload any text-based PDF document.",
            label_visibility="collapsed",
        )

if uploaded_file is not None:
    file_signature = f"{uploaded_file.name}:{uploaded_file.size}:{chunk_size}:{chunk_overlap}"
    if st.session_state.get("indexed_signature") != file_signature:
        with st.spinner("Indexing document..."):
            pdf_result = extract_text_from_pdf(
                uploaded_file.getvalue(), filename=uploaded_file.name
            )
            chunks = chunk_pages(
                pdf_result.pages, chunk_size=chunk_size, chunk_overlap=chunk_overlap
            )
            store = FAISSStore()
            if chunks:
                embedder = get_embedding_model()
                vectors = embedder.encode([c.text for c in chunks])
                store.build(chunks, vectors)

            st.session_state.pdf_result = pdf_result
            st.session_state.chunks = chunks
            st.session_state.vector_store = store
            st.session_state.indexed_signature = file_signature
            st.session_state.chat_history = []
            st.session_state.quiz_questions = []
            st.session_state.quiz_submitted = False
            st.rerun()

pdf_result = st.session_state.get("pdf_result")
vector_store: FAISSStore | None = st.session_state.get("vector_store")
chunks = st.session_state.get("chunks", [])


# --- Compact Metrics Strip ---
if pdf_result is not None:
    st.markdown(
        f"""
        <div class="sl-metrics-strip">
            <div class="sl-metric-card">
                <div class="sl-metric-label">Pages</div>
                <div class="sl-metric-value">{pdf_result.total_pages}</div>
            </div>
            <div class="sl-metric-card">
                <div class="sl-metric-label">Characters</div>
                <div class="sl-metric-value">{pdf_result.total_chars:,}</div>
            </div>
            <div class="sl-metric-card">
                <div class="sl-metric-label">Chunks</div>
                <div class="sl-metric-value">{len(chunks)}</div>
            </div>
            <div class="sl-metric-card">
                <div class="sl-metric-label">Accuracy</div>
                <div class="sl-metric-value">{st.session_state.tracker.overall_accuracy()}%</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --- Responsive Navigation (Top Segmented Bar on Desktop, Fixed Bottom Bar on Tablet/Mobile) ---
with st.container(key="nav_bar"):
    nav_cols = st.columns(len(NAV_ITEMS))
    for col, (view_id, label) in zip(nav_cols, NAV_ITEMS):
        with col:
            is_active = st.session_state.active_view == view_id
            if st.button(
                label,
                key=f"nav_{view_id}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_view = view_id
                st.rerun()


active_view = st.session_state.active_view


# --- View 1: Ask (RAG Q&A) ---
if active_view == "ask":
    st.markdown(
        '<div class="sl-section-title">Ask your document</div>'
        '<div class="sl-section-sub">Questions are answered using retrieved excerpts with page citations.</div>',
        unsafe_allow_html=True,
    )
    if pdf_result is None or vector_store is None or vector_store.size == 0:
        st.info("Upload a text-based PDF above to start asking questions.")
    else:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("sources"):
                    with st.expander("Source citations"):
                        for res in msg["sources"]:
                            st.markdown(
                                f"**Page {res.chunk.page_number}** · Similarity `{res.score:.3f}`\n\n"
                                f"> {res.chunk.text}"
                            )

        question = st.chat_input("Ask a question about your study material...")
        if question:
            st.session_state.chat_history.append({"role": "user", "content": question})
            embedder = get_embedding_model()
            q_vec = embedder.encode_query(question)
            sources = vector_store.search(q_vec, top_k=top_k)

            if gemini_client is None:
                answer_text = offline_answer_question(question, sources)
            else:
                with st.spinner("Synthesizing answer..."):
                    rag_resp = gemini_client.answer_question(question, sources)
                    answer_text = rag_resp.answer

            st.session_state.chat_history.append(
                {"role": "assistant", "content": answer_text, "sources": sources}
            )
            st.rerun()


# --- View 2: Notes & Topic Explainer ---
elif active_view == "notes":
    st.markdown(
        '<div class="sl-section-title">Notes & Topic Explainer</div>'
        '<div class="sl-section-sub">Generate structured revision notes or break down a specific concept.</div>',
        unsafe_allow_html=True,
    )
    if pdf_result is None or not pdf_result.full_text:
        st.info("Upload a PDF first to generate notes or explain topics.")
    else:
        col_left, col_right = st.columns(2, gap="large")
        with col_left:
            st.markdown("#### Study Notes")
            note_style = st.radio(
                "Style", options=["short", "detailed"], horizontal=True
            )
            if st.button("Generate Notes", type="primary", use_container_width=True):
                with st.spinner("Generating structured notes..."):
                    if gemini_client is None:
                        notes_md = offline_generate_notes(
                            pdf_result.full_text, style=note_style
                        )
                    else:
                        notes_md = generate_notes(
                            gemini_client, pdf_result.full_text, style=note_style
                        )
                    st.session_state.generated_notes = notes_md
            if st.session_state.get("generated_notes"):
                st.markdown(st.session_state.generated_notes)

        with col_right:
            st.markdown("#### Topic Explainer")
            topic_input = st.text_input(
                "Topic name", placeholder="e.g., Backpropagation, Eigenvalues"
            )
            if st.button("Explain Topic", use_container_width=True):
                if not topic_input.strip():
                    st.warning("Please enter a topic name.")
                else:
                    with st.spinner("Finding explanation..."):
                        if gemini_client is None and vector_store is not None:
                            embedder = get_embedding_model()
                            t_vec = embedder.encode_query(topic_input)
                            t_sources = vector_store.search(t_vec, top_k=3)
                            explanation = offline_explain_topic(topic_input, t_sources)
                        elif gemini_client is not None:
                            explanation = explain_topic(
                                gemini_client, topic_input, pdf_result.full_text
                            )
                        else:
                            explanation = "Please upload a valid text-based PDF first."
                        st.session_state.topic_explanation = explanation
            if st.session_state.get("topic_explanation"):
                st.markdown(st.session_state.topic_explanation)


# --- View 3: Interactive Quiz Generator ---
elif active_view == "quiz":
    st.markdown(
        '<div class="sl-section-title">Practice Quiz</div>'
        '<div class="sl-section-sub">Test your understanding with multiple-choice questions from your material.</div>',
        unsafe_allow_html=True,
    )
    if pdf_result is None or not pdf_result.full_text:
        st.info("Upload a PDF first to generate practice quizzes.")
    else:
        q_col1, q_col2 = st.columns([1, 2])
        with q_col1:
            num_q = st.slider("Questions", 3, 10, 5)
        with q_col2:
            focus_topic = st.text_input(
                "Focus topic (optional)", placeholder="Leave blank for full document"
            )

        if st.button("Generate Quiz", type="primary"):
            with st.spinner("Building questions..."):
                try:
                    if gemini_client is None:
                        questions = offline_generate_quiz(
                            pdf_result.full_text,
                            num_questions=num_q,
                            focus_topic=focus_topic,
                        )
                    else:
                        questions = generate_quiz(
                            gemini_client,
                            pdf_result.full_text,
                            num_questions=num_q,
                            focus_topic=focus_topic,
                        )
                    st.session_state.quiz_questions = questions
                    st.session_state.quiz_submitted = False
                except Exception as exc:
                    st.error(f"Could not generate quiz: {exc}")

        questions = st.session_state.get("quiz_questions", [])
        if questions:
            with st.form("quiz_form"):
                user_answers: list[int | None] = []
                for idx, q in enumerate(questions):
                    st.markdown(f"**Q{idx + 1}. ({q.topic})** {q.question}")
                    choice = st.radio(
                        f"Select answer for Q{idx + 1}",
                        options=list(range(len(q.options))),
                        format_func=lambda i, opts=q.options: opts[i],
                        index=None,
                        key=f"quiz_q_{idx}",
                        label_visibility="collapsed",
                    )
                    user_answers.append(choice)
                    st.divider()

                submitted = st.form_submit_button("Submit Quiz", type="primary")
                if submitted:
                    if any(a is None for a in user_answers):
                        st.warning("Please answer all questions before submitting.")
                    else:
                        results_batch = [
                            (q.topic, ans == q.correct_index)
                            for q, ans in zip(questions, user_answers)
                        ]
                        st.session_state.tracker.record_answers(results_batch)
                        st.session_state.quiz_submitted = True
                        st.session_state.last_quiz_answers = user_answers

            if st.session_state.get("quiz_submitted"):
                last_answers = st.session_state.get("last_quiz_answers", [])
                score = sum(
                    1 for q, a in zip(questions, last_answers) if a == q.correct_index
                )
                st.success(f"Score: **{score} / {len(questions)}**")
                for idx, (q, ans) in enumerate(zip(questions, last_answers)):
                    if ans == q.correct_index:
                        st.markdown(f"**Q{idx + 1} (Correct):** {q.explanation}")
                    else:
                        st.markdown(
                            f"**Q{idx + 1} (Incorrect):** Correct answer is **{q.options[q.correct_index]}**. "
                            f"{q.explanation}"
                        )


# --- View 4: Study Progress Dashboard ---
elif active_view == "progress":
    st.markdown(
        '<div class="sl-section-title">Study Progress</div>'
        '<div class="sl-section-sub">Track quiz accuracy across topics and spot areas that need review.</div>',
        unsafe_allow_html=True,
    )
    tracker: ProgressTracker = st.session_state.tracker
    summary_df = tracker.topic_summary()

    if summary_df.empty:
        st.info("No quiz attempts recorded yet. Complete a quiz in the Quiz tab.")
    else:
        weak = tracker.weak_topics(threshold=70.0)
        p1, p2, p3 = st.columns(3)
        p1.metric("Questions Answered", len(tracker.records))
        p2.metric("Overall Accuracy", f"{tracker.overall_accuracy()}%")
        p3.metric("Weak Topics (<70%)", len(weak))

        if weak:
            st.warning(f"Recommended to revise: {', '.join(weak)}")
        else:
            st.success("All practiced topics are at 70%+ accuracy.")

        st.markdown("#### Topic Performance")
        st.dataframe(summary_df, use_container_width=True, hide_index=True)
        st.bar_chart(summary_df.set_index("Topic")["Accuracy (%)"])

        if st.button("Reset Progress"):
            tracker.clear()
            st.rerun()


# --- View 5: PDF Inspector ---
elif active_view == "pdf":
    st.markdown(
        '<div class="sl-section-title">Document Inspector</div>'
        '<div class="sl-section-sub">Inspect extracted page-by-page text or download it as plain text.</div>',
        unsafe_allow_html=True,
    )
    if pdf_result is None:
        st.info("Upload a PDF above to inspect extracted text.")
    elif not pdf_result.full_text:
        st.warning("No selectable text found in this PDF.")
    else:
        st.download_button(
            label="Download Extracted Text (.txt)",
            data=pdf_result.full_text,
            file_name=f"{pdf_result.filename.rsplit('.', 1)[0]}_extracted.txt",
            mime="text/plain",
        )
        for page in pdf_result.pages:
            with st.expander(
                f"Page {page.page_number} ({page.char_count:,} chars)",
                expanded=(page.page_number == 1),
            ):
                st.text(page.text if page.text else "(Empty page)")
