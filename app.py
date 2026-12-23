"""StudyLens – AI-Powered Study Assistant (Full RAG, Notes, Quiz & Progress App)."""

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
from src.progress_tracker import ProgressTracker

load_dotenv()

PROGRESS_FILE = Path("data/progress.json")

st.set_page_config(
    page_title="StudyLens – AI Study Assistant",
    page_icon="📘",
    layout="wide",
)


@st.cache_resource(show_spinner="Loading Sentence-Transformer embedding model...")
def get_embedding_model() -> EmbeddingModel:
    """Cache the embedding model across Streamlit reruns."""
    return EmbeddingModel()


def get_gemini_client(api_key: str, model_name: str) -> GeminiStudyClient | None:
    if not api_key.strip():
        return None
    return GeminiStudyClient(api_key=api_key.strip(), model=model_name)


# --- Session State Initialization ---
if "tracker" not in st.session_state:
    st.session_state.tracker = ProgressTracker(storage_path=PROGRESS_FILE)
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "quiz_questions" not in st.session_state:
    st.session_state.quiz_questions = []
if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False


# --- Sidebar ---
with st.sidebar:
    st.title("📘 StudyLens")
    st.caption("AI-Powered Study Assistant (NLP + FAISS + Gemini)")
    st.divider()

    st.subheader("🔑 Gemini API Settings")
    default_key = os.getenv("GEMINI_API_KEY", "")
    api_key = st.text_input(
        "Gemini API Key",
        value=default_key,
        type="password",
        placeholder="Paste your GEMINI_API_KEY",
        help="Required for AI Q&A, Notes, Topic Explainer, and Quiz Generation.",
    )
    model_choice = st.selectbox(
        "Gemini Model",
        options=["gemini-2.5-flash", "gemini-2.5-pro"],
        index=0,
    )

    st.divider()
    st.subheader("⚙️ Chunking Settings")
    chunk_size = st.slider("Chunk Size (words)", 100, 500, 250, step=50)
    chunk_overlap = st.slider("Chunk Overlap (words)", 0, 150, 50, step=10)
    top_k = st.slider("Top-K Sources", 1, 8, 4)

    st.divider()
    st.subheader("Roadmap Status")
    st.markdown(
        """
        - ✅ **Phase 1:** PDF Upload & Extraction
        - ✅ **Phase 2:** Chunking & Embeddings
        - ✅ **Phase 3:** FAISS Semantic Search
        - ✅ **Phase 4:** RAG Question Answering
        - ✅ **Phase 5:** Notes & Quiz Generator
        - ✅ **Phase 6:** Study Progress Dashboard
        """
    )


# --- Main Header & PDF Ingestion ---
st.title("📘 StudyLens – AI-Powered Study Assistant")
st.write(
    "Upload your textbook chapter or study notes (PDF) to ask questions with source "
    "citations, generate notes, take AI quizzes, and track weak topics."
)

uploaded_file = st.file_uploader(
    "Upload Study Material (PDF)",
    type=["pdf"],
    help="Upload any text-based PDF document.",
)

if uploaded_file is not None:
    file_signature = f"{uploaded_file.name}:{uploaded_file.size}:{chunk_size}:{chunk_overlap}"
    if st.session_state.get("indexed_signature") != file_signature:
        with st.spinner("Extracting PDF, chunking text, and building FAISS vector index..."):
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

pdf_result = st.session_state.get("pdf_result")
vector_store: FAISSStore | None = st.session_state.get("vector_store")
chunks = st.session_state.get("chunks", [])
gemini_client = get_gemini_client(api_key, model_choice or DEFAULT_GEMINI_MODEL)

if pdf_result is not None:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Pages", pdf_result.total_pages)
    col2.metric("Characters", f"{pdf_result.total_chars:,}")
    col3.metric("Indexed Chunks", len(chunks))
    col4.metric("Quiz Accuracy", f"{st.session_state.tracker.overall_accuracy()}%")


tab_qa, tab_notes, tab_quiz, tab_progress, tab_pdf = st.tabs(
    [
        "💬 Ask AI (RAG)",
        "📝 Notes & Explainer",
        "🧠 Quiz Generator",
        "📊 Study Progress",
        "📄 PDF Inspector",
    ]
)

# --- Tab 1: RAG Question Answering ---
with tab_qa:
    if pdf_result is None or vector_store is None or vector_store.size == 0:
        st.info("👆 Upload a text-based PDF above to ask questions.")
    else:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("sources"):
                    with st.expander("📚 View Source Citations"):
                        for res in msg["sources"]:
                            st.markdown(
                                f"**Page {res.chunk.page_number}** (Similarity: `{res.score:.3f}`)\n\n"
                                f"> {res.chunk.text}"
                            )

        question = st.chat_input("Ask a question about your study material...")
        if question:
            st.session_state.chat_history.append({"role": "user", "content": question})
            embedder = get_embedding_model()
            q_vec = embedder.encode_query(question)
            sources = vector_store.search(q_vec, top_k=top_k)

            if gemini_client is None:
                answer_text = (
                    "⚠️ **Gemini API Key missing.** Add your `GEMINI_API_KEY` in the sidebar "
                    "to generate AI answers. Below are the most relevant excerpts found via FAISS:"
                )
            else:
                with st.spinner("Thinking with Gemini + FAISS..."):
                    rag_resp = gemini_client.answer_question(question, sources)
                    answer_text = rag_resp.answer

            st.session_state.chat_history.append(
                {"role": "assistant", "content": answer_text, "sources": sources}
            )
            st.rerun()

# --- Tab 2: Notes & Topic Explainer ---
with tab_notes:
    if pdf_result is None or not pdf_result.full_text:
        st.info("👆 Upload a PDF first to generate notes or explain topics.")
    elif gemini_client is None:
        st.warning("🔑 Enter your Gemini API Key in the sidebar to use Notes & Explainer.")
    else:
        col_left, col_right = st.columns(2)
        with col_left:
            st.subheader("Automatic Study Notes")
            note_style = st.radio(
                "Note Style", options=["short", "detailed"], horizontal=True
            )
            if st.button("✨ Generate Notes", use_container_width=True):
                with st.spinner("Generating structured notes..."):
                    notes_md = generate_notes(
                        gemini_client, pdf_result.full_text, style=note_style
                    )
                    st.session_state.generated_notes = notes_md
            if st.session_state.get("generated_notes"):
                st.markdown(st.session_state.generated_notes)

        with col_right:
            st.subheader("Simple Topic Explainer")
            topic_input = st.text_input(
                "Difficult Topic", placeholder="e.g., Backpropagation, Eigenvalues..."
            )
            if st.button("💡 Explain Simply", use_container_width=True):
                if not topic_input.strip():
                    st.warning("Please enter a topic name.")
                else:
                    with st.spinner("Simplifying topic..."):
                        explanation = explain_topic(
                            gemini_client, topic_input, pdf_result.full_text
                        )
                        st.session_state.topic_explanation = explanation
            if st.session_state.get("topic_explanation"):
                st.markdown(st.session_state.topic_explanation)

# --- Tab 3: Interactive Quiz Generator ---
with tab_quiz:
    if pdf_result is None or not pdf_result.full_text:
        st.info("👆 Upload a PDF first to generate practice quizzes.")
    elif gemini_client is None:
        st.warning("🔑 Enter your Gemini API Key in the sidebar to generate quizzes.")
    else:
        q_col1, q_col2 = st.columns([1, 2])
        with q_col1:
            num_q = st.slider("Number of Questions", 3, 10, 5)
        with q_col2:
            focus_topic = st.text_input(
                "Focus Topic (optional)", placeholder="Leave blank for full document"
            )

        if st.button("🎯 Generate New Quiz"):
            with st.spinner("Creating MCQs from your study material..."):
                try:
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

                submitted = st.form_submit_button("✅ Submit Quiz")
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
                st.success(f"🎉 Score: **{score} / {len(questions)}**")
                for idx, (q, ans) in enumerate(zip(questions, last_answers)):
                    if ans == q.correct_index:
                        st.markdown(f"✅ **Q{idx + 1}:** Correct! {q.explanation}")
                    else:
                        st.markdown(
                            f"❌ **Q{idx + 1}:** Correct answer is **{q.options[q.correct_index]}**. "
                            f"{q.explanation}"
                        )

# --- Tab 4: Study Progress Dashboard ---
with tab_progress:
    tracker: ProgressTracker = st.session_state.tracker
    summary_df = tracker.topic_summary()

    if summary_df.empty:
        st.info("No quiz attempts recorded yet. Complete a quiz in the **Quiz Generator** tab!")
    else:
        weak = tracker.weak_topics(threshold=70.0)
        p1, p2, p3 = st.columns(3)
        p1.metric("Total Questions Answered", len(tracker.records))
        p2.metric("Overall Accuracy", f"{tracker.overall_accuracy()}%")
        p3.metric("Weak Topics (<70%)", len(weak))

        if weak:
            st.warning(
                f"🎯 **Recommended Topics to Revise:** {', '.join(weak)}"
            )
        else:
            st.success("🌟 Great job! All practiced topics are at 70%+ accuracy.")

        st.subheader("Topic-Wise Performance")
        st.dataframe(summary_df, use_container_width=True, hide_index=True)
        st.bar_chart(summary_df.set_index("Topic")["Accuracy (%)"])

        if st.button("🗑️ Reset Progress"):
            tracker.clear()
            st.rerun()

# --- Tab 5: PDF Inspector ---
with tab_pdf:
    if pdf_result is None:
        st.info("👆 Upload a PDF above to inspect extracted text.")
    elif not pdf_result.full_text:
        st.warning("No selectable text found in this PDF.")
    else:
        st.download_button(
            label="⬇️ Download Extracted Text (.txt)",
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
