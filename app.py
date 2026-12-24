"""StudyLens – Full-Featured AI Study Workspace (RAG, Notes, Flashcards, Quiz, Analytics & History)."""

import html
import os
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st

from src.auth import (
    UserProfile,
    create_local_user,
    exchange_google_code,
    get_google_auth_url,
    is_google_oauth_configured,
)
from src.chunker import chunk_pages
from src.embeddings import EmbeddingModel
from src.history_store import HistoryStore
from src.offline_tools import (
    offline_answer_question,
    offline_explain_topic,
    offline_generate_flashcards,
    offline_generate_notes,
    offline_generate_quiz,
    offline_suggested_questions,
)
from src.pdf_parser import extract_text_from_pdf
from src.progress_tracker import ProgressTracker
from src.rag_engine import DEFAULT_GEMINI_MODEL, GeminiStudyClient
from src.styles import CUSTOM_CSS
from src.study_tools import (
    explain_topic,
    generate_flashcards,
    generate_notes,
    generate_quiz,
)
from src.vector_store import FAISSStore

load_dotenv()

NAV_ITEMS = [
    ("ask", "💬 Ask"),
    ("notes", "📝 Notes"),
    ("cards", "🃏 Cards"),
    ("quiz", "🎯 Quiz"),
    ("stats", "📊 Stats"),
    ("history", "🗂️ Vault"),
]

st.set_page_config(
    page_title="StudyLens — AI Study Workspace",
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


def save_env_var(key: str, value: str, env_path: Path = Path(".env")) -> None:
    """Persist a key=value pair to local .env."""
    cleaned = value.strip()
    lines: list[str] = []
    if env_path.exists():
        lines = [
            ln
            for ln in env_path.read_text(encoding="utf-8").splitlines()
            if not ln.startswith(f"{key}=")
        ]
    lines.append(f"{key}={cleaned}")
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# --- Handle Google OAuth Callback if ?code= is present ---
oauth_code = st.query_params.get("code")
if oauth_code and "user_profile" not in st.session_state:
    try:
        st.session_state.user_profile = exchange_google_code(str(oauth_code))
        st.query_params.clear()
        st.rerun()
    except Exception as exc:
        st.query_params.clear()
        st.session_state.auth_error = f"Google sign-in failed: {exc}"


# --- Session State Initialization ---
if "user_profile" not in st.session_state:
    st.session_state.user_profile = create_local_user("Guest Student", "guest@studylens.local")

user: UserProfile = st.session_state.user_profile
progress_path = Path(f"data/progress_{user.user_id}.json")

if st.session_state.get("tracker_user") != user.user_id:
    st.session_state.tracker = ProgressTracker(storage_path=progress_path)
    st.session_state.tracker_user = user.user_id

if st.session_state.get("history_user") != user.user_id:
    st.session_state.history_store = HistoryStore(user_id=user.user_id)
    st.session_state.history_user = user.user_id

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "quiz_questions" not in st.session_state:
    st.session_state.quiz_questions = []
if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False
if "flashcards" not in st.session_state:
    st.session_state.flashcards = []
if "card_index" not in st.session_state:
    st.session_state.card_index = 0
if "card_flipped" not in st.session_state:
    st.session_state.card_flipped = False
if "active_view" not in st.session_state:
    st.session_state.active_view = "ask"

history_store: HistoryStore = st.session_state.history_store
tracker: ProgressTracker = st.session_state.tracker


# --- Sidebar: Account, AI Mode & Retrieval Settings ---
with st.sidebar:
    st.markdown("### StudyLens Account")
    if st.session_state.get("auth_error"):
        st.error(st.session_state.pop("auth_error"))

    if user.provider == "guest":
        if is_google_oauth_configured():
            auth_url = get_google_auth_url()
            st.link_button("Sign in with Google", auth_url, type="primary", use_container_width=True)
        else:
            with st.expander("Sign in / Switch Profile", expanded=False):
                with st.form("local_signin_form"):
                    u_name = st.text_input("Your Name", placeholder="e.g., Harshit")
                    u_email = st.text_input("Email", placeholder="you@gmail.com")
                    if st.form_submit_button("Sign In", type="primary", use_container_width=True):
                        st.session_state.user_profile = create_local_user(u_name, u_email)
                        st.rerun()
                st.caption(
                    "To enable real **Google OAuth**, add `GOOGLE_CLIENT_ID` and "
                    "`GOOGLE_CLIENT_SECRET` to `.env`."
                )
    else:
        st.success(f"Signed in as **{user.name}** ({user.email})")
        if st.button("Sign Out", use_container_width=True):
            st.session_state.user_profile = create_local_user(
                "Guest Student", "guest@studylens.local"
            )
            st.rerun()

    st.divider()
    st.markdown("### AI Engine")
    default_key = os.getenv("GEMINI_API_KEY", "")
    api_key = st.text_input(
        "Gemini API Key (Optional)",
        value=default_key,
        type="password",
        placeholder="Leave blank for Free Offline Mode",
    )
    if api_key.strip():
        st.caption("Gemini AI Mode active")
        if api_key.strip() != default_key and st.button(
            "Save Key Locally", use_container_width=True
        ):
            save_env_var("GEMINI_API_KEY", api_key)
            st.toast("Saved GEMINI_API_KEY to .env")
        model_choice = st.selectbox(
            "Model", options=["gemini-2.5-flash", "gemini-2.5-pro"], index=0
        )
    else:
        st.caption("Free Offline Mode active (no key needed)")
        model_choice = DEFAULT_GEMINI_MODEL

    with st.expander("Get a free Gemini API key (30 sec)"):
        st.markdown(
            "1. Open **[Google AI Studio](https://aistudio.google.com/apikey)**.\n"
            "2. Sign in with Google & click **Create API key**.\n"
            "3. Paste it in the box above."
        )

    st.divider()
    st.markdown("### Retrieval Settings")
    chunk_size = st.slider("Chunk size (words)", 100, 500, 250, step=50)
    chunk_overlap = st.slider("Chunk overlap (words)", 0, 150, 50, step=10)
    top_k = st.slider("Top-K sources", 1, 8, 4)


# --- Hero Topbar ---
gemini_client = get_gemini_client(api_key, model_choice or DEFAULT_GEMINI_MODEL)
pdf_result = st.session_state.get("pdf_result")

mode_label = "Gemini AI" if gemini_client is not None else "Free Offline Mode"
dot_cls = "sl-live-dot ai" if gemini_client is not None else "sl-live-dot"
doc_label = html.escape(pdf_result.filename) if pdf_result is not None else "No PDF Loaded"

initials = "".join(part[0].upper() for part in user.name.split()[:2]) or "S"
avatar_html = (
    f'<img src="{html.escape(user.avatar_url)}" alt="avatar" />'
    if user.avatar_url
    else html.escape(initials)
)

st.markdown(
    f"""
    <div class="sl-hero">
        <div class="sl-hero-left">
            <div class="sl-brand-row">
                <div class="sl-logo-badge">S</div>
                <span class="sl-wordmark">StudyLens</span>
                <span class="sl-pro-tag">Pro Workspace</span>
            </div>
            <div class="sl-tagline">Grounded AI Q&A, Smart Notes, 3D Flashcards, Adaptive Quizzes & Study Vault</div>
        </div>
        <div class="sl-hero-right">
            <span class="sl-glass-pill">{doc_label}</span>
            <span class="sl-glass-pill"><span class="{dot_cls}"></span>{mode_label}</span>
            <span class="sl-avatar-chip">
                <span class="sl-avatar-circle">{avatar_html}</span>
                <span>{html.escape(user.name)}</span>
            </span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --- PDF Uploader ---
if pdf_result is None:
    uploaded_file = st.file_uploader(
        "Upload your study material (PDF)",
        type=["pdf"],
        help="Upload any text-based textbook, lecture slides, or notes PDF.",
    )
else:
    with st.expander("Switch or upload another PDF", expanded=False):
        uploaded_file = st.file_uploader(
            "Upload new PDF",
            type=["pdf"],
            label_visibility="collapsed",
        )

if uploaded_file is not None:
    file_signature = f"{uploaded_file.name}:{uploaded_file.size}:{chunk_size}:{chunk_overlap}"
    if st.session_state.get("indexed_signature") != file_signature:
        with st.spinner("Extracting text & building FAISS semantic index..."):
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
            st.session_state.flashcards = []
            st.session_state.card_index = 0
            st.session_state.card_flipped = False
            st.rerun()

pdf_result = st.session_state.get("pdf_result")
vector_store: FAISSStore | None = st.session_state.get("vector_store")
chunks = st.session_state.get("chunks", [])


# --- KPI Strip ---
if pdf_result is not None:
    st.markdown(
        f"""
        <div class="sl-kpi-grid">
            <div class="sl-kpi-card">
                <div class="sl-kpi-label">Pages</div>
                <div class="sl-kpi-value">{pdf_result.total_pages}</div>
            </div>
            <div class="sl-kpi-card">
                <div class="sl-kpi-label">Indexed Chunks</div>
                <div class="sl-kpi-value">{len(chunks)}</div>
            </div>
            <div class="sl-kpi-card">
                <div class="sl-kpi-label">Quiz Accuracy</div>
                <div class="sl-kpi-value">{tracker.overall_accuracy()}%</div>
            </div>
            <div class="sl-kpi-card">
                <div class="sl-kpi-label">Focus Time</div>
                <div class="sl-kpi-value">{history_store.data.stats.total_focus_minutes}m</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --- Responsive Navigation (Top Segmented Bar on Desktop, Fixed Bottom App Bar on Mobile/Tablet) ---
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


def handle_question(question_text: str) -> None:
    """Process a Q&A query, update chat_history, and persist to HistoryStore."""
    assert pdf_result is not None and vector_store is not None
    st.session_state.chat_history.append({"role": "user", "content": question_text})
    embedder = get_embedding_model()
    q_vec = embedder.encode_query(question_text)
    sources = vector_store.search(q_vec, top_k=top_k)

    if gemini_client is None:
        answer_text = offline_answer_question(question_text, sources)
        used_mode = "offline"
    else:
        with st.spinner("Thinking with Gemini + FAISS..."):
            rag_resp = gemini_client.answer_question(question_text, sources)
            answer_text = rag_resp.answer
            used_mode = "gemini"

    st.session_state.chat_history.append(
        {"role": "assistant", "content": answer_text, "sources": sources}
    )
    history_store.add_chat(
        document=pdf_result.filename,
        question=question_text,
        answer=answer_text,
        mode=used_mode,
    )
    st.rerun()


active_view = st.session_state.active_view


# --- VIEW 1: ASK AI (RAG CHAT) ---
if active_view == "ask":
    st.markdown(
        '<div class="sl-section-card">'
        '<div class="sl-section-title">Ask Your Document</div>'
        '<div class="sl-section-sub">Context-aware answers grounded in your PDF with exact page citations and auto-saved history.</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    if pdf_result is None or vector_store is None or vector_store.size == 0:
        st.info("Upload a text-based PDF above to unlock Q&A, Notes, Flashcards, and Quizzes.")
    else:
        if not st.session_state.chat_history:
            suggestions = offline_suggested_questions(pdf_result.full_text, count=4)
            if suggestions:
                st.markdown("**Suggested questions from this PDF:**")
                s_cols = st.columns(2)
                for idx, sug in enumerate(suggestions):
                    with s_cols[idx % 2]:
                        if st.button(sug, key=f"sug_{idx}", use_container_width=True):
                            handle_question(sug)

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("sources"):
                    with st.expander("View Source Citations"):
                        for res in msg["sources"]:
                            st.markdown(
                                f"**Page {res.chunk.page_number}** · Relevance `{res.score:.3f}`\n\n"
                                f"> {res.chunk.text}"
                            )

        question = st.chat_input("Ask anything about your study material...")
        if question:
            handle_question(question)


# --- VIEW 2: NOTES & EXPLAINER ---
elif active_view == "notes":
    st.markdown(
        '<div class="sl-section-card">'
        '<div class="sl-section-title">Smart Notes & Concept Explainer</div>'
        '<div class="sl-section-sub">Generate revision notes, exam cheat sheets, or simple topic breakdowns and save them to your Vault.</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    if pdf_result is None or not pdf_result.full_text:
        st.info("Upload a PDF first to generate notes or explain concepts.")
    else:
        col_left, col_right = st.columns(2, gap="large")
        with col_left:
            st.markdown("#### Study Notes Generator")
            note_style = st.radio(
                "Note Format",
                options=["short", "detailed", "cheat_sheet"],
                format_func=lambda x: {
                    "short": "Quick Revision",
                    "detailed": "Detailed Guide",
                    "cheat_sheet": "Exam Cheat Sheet",
                }[x],
                horizontal=True,
            )
            if st.button("Generate Notes", type="primary", use_container_width=True):
                with st.spinner("Creating structured notes..."):
                    if gemini_client is None:
                        notes_md = offline_generate_notes(
                            pdf_result.full_text, style=note_style
                        )
                    else:
                        notes_md = generate_notes(
                            gemini_client, pdf_result.full_text, style=note_style
                        )
                    st.session_state.generated_notes = notes_md
                    history_store.add_note(
                        document=pdf_result.filename,
                        style=note_style,
                        content=notes_md,
                    )

            if st.session_state.get("generated_notes"):
                st.download_button(
                    "Download Notes (.md)",
                    data=st.session_state.generated_notes,
                    file_name=f"{pdf_result.filename.rsplit('.', 1)[0]}_notes.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
                st.markdown(st.session_state.generated_notes)

        with col_right:
            st.markdown("#### Concept Explainer")
            topic_input = st.text_input(
                "Topic or Term", placeholder="e.g., Backpropagation, Eigenvalues"
            )
            if st.button("Explain Simply", type="primary", use_container_width=True):
                if not topic_input.strip():
                    st.warning("Please enter a topic name.")
                else:
                    with st.spinner("Preparing explanation..."):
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


# --- VIEW 3: INTERACTIVE FLASHCARDS ---
elif active_view == "cards":
    st.markdown(
        '<div class="sl-section-card">'
        '<div class="sl-section-title">Active Recall Flashcards</div>'
        '<div class="sl-section-sub">Flip through auto-generated study cards and track mastery.</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    if pdf_result is None or not pdf_result.full_text:
        st.info("Upload a PDF first to generate flashcards.")
    else:
        fc_col1, fc_col2 = st.columns([2, 1])
        with fc_col1:
            num_cards = st.slider("Number of Flashcards", 4, 15, 8)
        with fc_col2:
            st.write("")
            if st.button("Generate Deck", type="primary", use_container_width=True):
                with st.spinner("Building flashcard deck..."):
                    try:
                        if gemini_client is None:
                            cards = offline_generate_flashcards(
                                pdf_result.full_text, num_cards=num_cards
                            )
                        else:
                            cards = generate_flashcards(
                                gemini_client, pdf_result.full_text, num_cards=num_cards
                            )
                        st.session_state.flashcards = cards
                        st.session_state.card_index = 0
                        st.session_state.card_flipped = False
                    except Exception as exc:
                        st.error(f"Could not generate flashcards: {exc}")

        cards = st.session_state.get("flashcards", [])
        if cards:
            idx = st.session_state.card_index % len(cards)
            card = cards[idx]
            is_back = st.session_state.card_flipped
            side_cls = "sl-flashcard back" if is_back else "sl-flashcard"
            side_label = f"ANSWER · {card.topic}" if is_back else f"QUESTION {idx + 1}/{len(cards)} · {card.topic}"
            card_body = html.escape(card.back if is_back else card.front)

            st.markdown(
                f"""
                <div class="sl-flashcard-wrap">
                    <div class="{side_cls}">
                        <span class="sl-card-tag">{html.escape(side_label)}</span>
                        <div class="sl-card-text">{card_body}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            b1, b2, b3, b4 = st.columns(4)
            with b1:
                if st.button("Previous", use_container_width=True):
                    st.session_state.card_index = (idx - 1) % len(cards)
                    st.session_state.card_flipped = False
                    st.rerun()
            with b2:
                if st.button("Flip Card", type="primary", use_container_width=True):
                    st.session_state.card_flipped = not is_back
                    st.rerun()
            with b3:
                if st.button("Got It", use_container_width=True):
                    history_store.record_flashcard(mastered=True)
                    st.session_state.card_index = (idx + 1) % len(cards)
                    st.session_state.card_flipped = False
                    st.toast("Marked as mastered!")
                    st.rerun()
            with b4:
                if st.button("Review Again", use_container_width=True):
                    history_store.record_flashcard(mastered=False)
                    st.session_state.card_index = (idx + 1) % len(cards)
                    st.session_state.card_flipped = False
                    st.rerun()


# --- VIEW 4: PRACTICE QUIZ ---
elif active_view == "quiz":
    st.markdown(
        '<div class="sl-section-card">'
        '<div class="sl-section-title">Adaptive Quiz Simulator</div>'
        '<div class="sl-section-sub">Practice MCQs grounded in your material with instant explanations and weak-topic detection.</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    if pdf_result is None or not pdf_result.full_text:
        st.info("Upload a PDF first to generate practice quizzes.")
    else:
        q_col1, q_col2 = st.columns([1, 2])
        with q_col1:
            num_q = st.slider("Number of Questions", 3, 12, 5)
        with q_col2:
            focus_topic = st.text_input(
                "Focus Topic (optional)", placeholder="Leave blank for full document"
            )

        if st.button("Generate New Quiz", type="primary"):
            with st.spinner("Creating MCQs..."):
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

                if st.form_submit_button("Submit Quiz", type="primary"):
                    if any(a is None for a in user_answers):
                        st.warning("Please answer all questions before submitting.")
                    else:
                        results_batch = [
                            (q.topic, ans == q.correct_index)
                            for q, ans in zip(questions, user_answers)
                        ]
                        tracker.record_answers(results_batch)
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
                        st.markdown(f"✅ **Q{idx + 1}:** {q.explanation}")
                    else:
                        st.markdown(
                            f"❌ **Q{idx + 1}:** Correct answer is **{q.options[q.correct_index]}**. "
                            f"{q.explanation}"
                        )


# --- VIEW 5: ANALYTICS & FOCUS TRACKER ---
elif active_view == "stats":
    st.markdown(
        '<div class="sl-section-card">'
        '<div class="sl-section-title">Study Analytics & Focus Log</div>'
        '<div class="sl-section-sub">Monitor topic mastery, flashcard retention, and log Pomodoro study sessions.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    stats = history_store.data.stats
    summary_df = tracker.topic_summary()
    weak = tracker.weak_topics(threshold=70.0) if not summary_df.empty else []

    st.markdown(
        f"""
        <div class="sl-kpi-grid">
            <div class="sl-kpi-card">
                <div class="sl-kpi-label">Questions Answered</div>
                <div class="sl-kpi-value">{len(tracker.records)}</div>
            </div>
            <div class="sl-kpi-card">
                <div class="sl-kpi-label">Quiz Accuracy</div>
                <div class="sl-kpi-value">{tracker.overall_accuracy()}%</div>
            </div>
            <div class="sl-kpi-card">
                <div class="sl-kpi-label">Cards Mastered</div>
                <div class="sl-kpi-value">{stats.flashcards_mastered}/{stats.flashcards_reviewed}</div>
            </div>
            <div class="sl-kpi-card">
                <div class="sl-kpi-label">Focus Minutes</div>
                <div class="sl-kpi-value">{stats.total_focus_minutes}m</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    f_col1, f_col2 = st.columns([2, 1])
    with f_col1:
        focus_mins = st.slider("Log Study Session (minutes)", 5, 90, 25, step=5)
    with f_col2:
        st.write("")
        if st.button("Log Focus Session", type="primary", use_container_width=True):
            history_store.record_focus_minutes(focus_mins)
            st.toast(f"Logged {focus_mins} minutes of focused study!")
            st.rerun()

    if summary_df.empty:
        st.info("Complete a quiz in the Quiz tab to see topic-wise performance charts.")
    else:
        if weak:
            st.warning(f"Recommended Topics to Revise (<70%): {', '.join(weak)}")
        else:
            st.success("All practiced topics are at 70%+ accuracy.")

        st.dataframe(summary_df, use_container_width=True, hide_index=True)
        st.bar_chart(summary_df.set_index("Topic")["Accuracy (%)"])

        c1, c2 = st.columns(2)
        with c1:
            st.download_button(
                "Export Progress (.csv)",
                data=summary_df.to_csv(index=False),
                file_name="studylens_progress.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with c2:
            if st.button("Reset Quiz Progress", use_container_width=True):
                tracker.clear()
                st.rerun()


# --- VIEW 6: HISTORY & DOCUMENT VAULT ---
elif active_view == "history":
    st.markdown(
        '<div class="sl-section-card">'
        '<div class="sl-section-title">History & Document Vault</div>'
        '<div class="sl-section-sub">Browse past Q&A sessions, saved notes, and search inside your uploaded PDF.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    vault_tab1, vault_tab2, vault_tab3 = st.tabs(
        ["Q&A History", "Saved Notes", "PDF Inspector"]
    )

    with vault_tab1:
        chats = history_store.data.chats
        if not chats:
            st.info("No saved Q&A history yet. Ask a question in the Ask tab!")
        else:
            search_q = st.text_input("Search Q&A history", placeholder="Filter by keyword or document...")
            filtered = [
                c
                for c in chats
                if not search_q.strip()
                or search_q.lower() in c.question.lower()
                or search_q.lower() in c.document.lower()
            ]
            for item in filtered[:25]:
                st.markdown(
                    f"""
                    <div class="sl-history-item">
                        <div class="sl-history-meta">{html.escape(item.timestamp)} · {html.escape(item.document)} · {html.escape(item.mode.upper())}</div>
                        <strong>Q: {html.escape(item.question)}</strong>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                with st.expander("View Answer"):
                    st.markdown(item.answer)

            if st.button("Clear All History"):
                history_store.clear_all()
                st.rerun()

    with vault_tab2:
        saved_notes = history_store.data.notes
        if not saved_notes:
            st.info("No saved notes yet. Generate notes in the Notes tab!")
        else:
            for idx, note in enumerate(saved_notes[:20]):
                with st.expander(f"{note.document} · {note.style} ({note.timestamp})"):
                    st.download_button(
                        "Download (.md)",
                        data=note.content,
                        file_name=f"notes_{idx + 1}.md",
                        mime="text/markdown",
                        key=f"dl_note_{idx}",
                    )
                    st.markdown(note.content)

    with vault_tab3:
        if pdf_result is None:
            st.info("Upload a PDF above to inspect its pages.")
        elif not pdf_result.full_text:
            st.warning("No selectable text found in this PDF.")
        else:
            st.download_button(
                label="Download Extracted Text (.txt)",
                data=pdf_result.full_text,
                file_name=f"{pdf_result.filename.rsplit('.', 1)[0]}_extracted.txt",
                mime="text/plain",
            )
            pdf_filter = st.text_input("Search inside PDF pages", placeholder="Type a keyword...")
            for page in pdf_result.pages:
                if pdf_filter.strip() and pdf_filter.lower() not in page.text.lower():
                    continue
                with st.expander(
                    f"Page {page.page_number} ({page.char_count:,} chars)",
                    expanded=(page.page_number == 1 and not pdf_filter.strip()),
                ):
                    st.text(page.text if page.text else "(Empty page)")
