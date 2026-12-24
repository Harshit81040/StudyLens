"""StudyLens Pro — Starlette + Uvicorn Web Application Backend."""

from dataclasses import asdict
import os
from pathlib import Path
from dotenv import load_dotenv
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, RedirectResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
import uvicorn

from src.auth import (
    UserProfile,
    create_local_user,
    exchange_google_code,
    get_google_auth_url,
    is_google_oauth_configured,
)
from src.chunker import TextChunk, chunk_pages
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
from src.pdf_parser import PDFExtractionResult, PageText, extract_text_from_pdf
from src.progress_tracker import ProgressTracker
from src.rag_engine import DEFAULT_GEMINI_MODEL, GeminiStudyClient
from src.study_tools import (
    explain_topic,
    generate_flashcards,
    generate_notes,
    generate_quiz,
)
from src.vector_store import FAISSStore

load_dotenv()

STATIC_DIR = Path("static")

# In-memory active workspace state (single-user local server + per-user persistent disk stores)
_EMBEDDER: EmbeddingModel | None = None
_ACTIVE_USER: UserProfile = create_local_user("Guest Student", "guest@studylens.local")
_ACTIVE_PDF: PDFExtractionResult | None = None
_ACTIVE_CHUNKS: list[TextChunk] = []
_ACTIVE_STORE: FAISSStore | None = None


def _get_embedder() -> EmbeddingModel:
    global _EMBEDDER
    if _EMBEDDER is None:
        _EMBEDDER = EmbeddingModel()
    return _EMBEDDER


def _get_history_store() -> HistoryStore:
    return HistoryStore(user_id=_ACTIVE_USER.user_id)


def _get_progress_tracker() -> ProgressTracker:
    return ProgressTracker(storage_path=Path(f"data/progress_{_ACTIVE_USER.user_id}.json"))


def _get_gemini_client(api_key: str = "", model: str = DEFAULT_GEMINI_MODEL) -> GeminiStudyClient | None:
    key = api_key.strip() or os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    return GeminiStudyClient(api_key=key, model=model or DEFAULT_GEMINI_MODEL)


def _save_env_var(key: str, value: str, env_path: Path = Path(".env")) -> None:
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
    os.environ[key] = cleaned


def _build_index_from_pdf(pdf_res: PDFExtractionResult, chunk_size: int = 250, overlap: int = 50) -> None:
    global _ACTIVE_PDF, _ACTIVE_CHUNKS, _ACTIVE_STORE
    chunks = chunk_pages(pdf_res.pages, chunk_size=chunk_size, chunk_overlap=overlap)
    store = FAISSStore()
    if chunks:
        embedder = _get_embedder()
        vectors = embedder.encode([c.text for c in chunks])
        store.build(chunks, vectors)
    _ACTIVE_PDF = pdf_res
    _ACTIVE_CHUNKS = chunks
    _ACTIVE_STORE = store


async def index_page(request: Request):
    global _ACTIVE_USER
    code = request.query_params.get("code")
    if code:
        try:
            _ACTIVE_USER = exchange_google_code(code)
            return RedirectResponse(url="/")
        except Exception:
            pass
    return FileResponse(STATIC_DIR / "index.html")


async def api_state(request: Request):
    history = _get_history_store()
    tracker = _get_progress_tracker()
    df = tracker.topic_summary()
    topics = df.to_dict(orient="records") if not df.empty else []
    weak = tracker.weak_topics(threshold=70.0) if not df.empty else []
    has_key = bool(os.getenv("GEMINI_API_KEY", "").strip())

    doc_info = None
    suggested: list[str] = []
    pages_preview: list[dict] = []
    if _ACTIVE_PDF is not None:
        doc_info = {
            "filename": _ACTIVE_PDF.filename,
            "total_pages": _ACTIVE_PDF.total_pages,
            "total_chars": _ACTIVE_PDF.total_chars,
            "total_chunks": len(_ACTIVE_CHUNKS),
        }
        suggested = offline_suggested_questions(_ACTIVE_PDF.full_text, count=4)
        pages_preview = [
            {"page": p.page_number, "chars": p.char_count, "text": p.text}
            for p in _ACTIVE_PDF.pages
        ]

    return JSONResponse(
        {
            "user": asdict(_ACTIVE_USER),
            "google_oauth_configured": is_google_oauth_configured(),
            "google_auth_url": get_google_auth_url() if is_google_oauth_configured() else "",
            "has_gemini_key": has_key,
            "document": doc_info,
            "suggested_questions": suggested,
            "pages": pages_preview,
            "stats": {
                "questions_answered": len(tracker.records),
                "overall_accuracy": tracker.overall_accuracy(),
                "weak_topics": weak,
                "topics": topics,
                "focus_minutes": history.data.stats.total_focus_minutes,
                "flashcards_reviewed": history.data.stats.flashcards_reviewed,
                "flashcards_mastered": history.data.stats.flashcards_mastered,
            },
            "history": {
                "chats": [asdict(c) for c in history.data.chats],
                "notes": [asdict(n) for n in history.data.notes],
            },
        }
    )


async def api_login(request: Request):
    global _ACTIVE_USER
    body = await request.json()
    name = str(body.get("name", "")).strip()
    email = str(body.get("email", "")).strip()
    _ACTIVE_USER = create_local_user(name, email)
    return JSONResponse({"ok": True, "user": asdict(_ACTIVE_USER)})


async def api_logout(request: Request):
    global _ACTIVE_USER
    _ACTIVE_USER = create_local_user("Guest Student", "guest@studylens.local")
    return JSONResponse({"ok": True, "user": asdict(_ACTIVE_USER)})


async def api_save_apikey(request: Request):
    body = await request.json()
    key = str(body.get("api_key", "")).strip()
    if key:
        _save_env_var("GEMINI_API_KEY", key)
    else:
        os.environ.pop("GEMINI_API_KEY", None)
    return JSONResponse({"ok": True, "has_gemini_key": bool(key)})


async def api_upload_pdf(request: Request):
    form = await request.form()
    upload = form.get("file")
    if upload is None:
        return JSONResponse({"error": "No PDF file provided."}, status_code=400)
    raw_bytes = await upload.read()
    filename = getattr(upload, "filename", "document.pdf") or "document.pdf"
    try:
        pdf_res = extract_text_from_pdf(raw_bytes, filename=filename)
        _build_index_from_pdf(pdf_res)
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)

    return JSONResponse(
        {
            "ok": True,
            "document": {
                "filename": pdf_res.filename,
                "total_pages": pdf_res.total_pages,
                "total_chars": pdf_res.total_chars,
                "total_chunks": len(_ACTIVE_CHUNKS),
            },
        }
    )


async def api_load_sample(request: Request):
    sample_pages = [
        PageText(
            page_number=1,
            text=(
                "Machine Learning is a branch of artificial intelligence that enables computers to learn patterns "
                "from data without being explicitly programmed. Supervised learning trains models on labeled datasets "
                "to perform classification or regression. Unsupervised learning discovers hidden structures, such as "
                "clusters or dimensionality reductions, in unlabeled data. Reinforcement learning optimizes an agent's "
                "actions through trial-and-error rewards in an environment."
            ),
        ),
        PageText(
            page_number=2,
            text=(
                "Neural Networks consist of interconnected layers of artificial neurons that transform inputs using "
                "weights, biases, and non-linear activation functions like ReLU or Sigmoid. Backpropagation is the "
                "core algorithm used to train neural networks by computing gradients of the loss function with respect "
                "to each weight via the chain rule. Gradient Descent updates weights in the opposite direction of the "
                "gradient to minimize prediction error."
            ),
        ),
        PageText(
            page_number=3,
            text=(
                "Overfitting occurs when a model memorizes noise in the training data and performs poorly on unseen "
                "test data. Regularization techniques such as Dropout, L2 Weight Decay, and Early Stopping help prevent "
                "overfitting. Cross-Validation splits data into k folds to reliably estimate generalization performance. "
                "Transformers use Self-Attention mechanisms to model long-range dependencies in text and power modern LLMs."
            ),
        ),
    ]
    full_text = "\n\n".join(p.text for p in sample_pages)
    pdf_res = PDFExtractionResult(
        filename="Sample_Machine_Learning_Notes.pdf",
        total_pages=len(sample_pages),
        pages=sample_pages,
        full_text=full_text,
        total_chars=len(full_text),
    )
    _build_index_from_pdf(pdf_res)
    return JSONResponse({"ok": True, "filename": pdf_res.filename})


async def api_ask(request: Request):
    if _ACTIVE_PDF is None or _ACTIVE_STORE is None or _ACTIVE_STORE.size == 0:
        return JSONResponse({"error": "Please upload a PDF or load the sample notes first."}, status_code=400)
    body = await request.json()
    question = str(body.get("question", "")).strip()
    if not question:
        return JSONResponse({"error": "Question cannot be empty."}, status_code=400)

    embedder = _get_embedder()
    q_vec = embedder.encode_query(question)
    sources = _ACTIVE_STORE.search(q_vec, top_k=int(body.get("top_k", 4)))

    client = _get_gemini_client(str(body.get("api_key", "")), str(body.get("model", DEFAULT_GEMINI_MODEL)))
    if client is None:
        answer = offline_answer_question(question, sources)
        mode = "offline"
    else:
        rag_resp = client.answer_question(question, sources)
        answer = rag_resp.answer
        mode = "gemini"

    _get_history_store().add_chat(
        document=_ACTIVE_PDF.filename,
        question=question,
        answer=answer,
        mode=mode,
    )
    return JSONResponse(
        {
            "answer": answer,
            "mode": mode,
            "sources": [
                {"page": r.chunk.page_number, "score": round(r.score, 3), "text": r.chunk.text}
                for r in sources
            ],
        }
    )


async def api_notes(request: Request):
    if _ACTIVE_PDF is None or not _ACTIVE_PDF.full_text:
        return JSONResponse({"error": "Please upload a PDF or load sample notes first."}, status_code=400)
    body = await request.json()
    style = str(body.get("style", "short"))
    client = _get_gemini_client(str(body.get("api_key", "")), str(body.get("model", DEFAULT_GEMINI_MODEL)))
    if client is None:
        notes = offline_generate_notes(_ACTIVE_PDF.full_text, style=style)
        mode = "offline"
    else:
        notes = generate_notes(client, _ACTIVE_PDF.full_text, style=style)
        mode = "gemini"

    _get_history_store().add_note(document=_ACTIVE_PDF.filename, style=style, content=notes)
    return JSONResponse({"notes": notes, "mode": mode, "filename": _ACTIVE_PDF.filename})


async def api_explain(request: Request):
    if _ACTIVE_PDF is None or not _ACTIVE_PDF.full_text or _ACTIVE_STORE is None:
        return JSONResponse({"error": "Please upload a PDF or load sample notes first."}, status_code=400)
    body = await request.json()
    topic = str(body.get("topic", "")).strip()
    if not topic:
        return JSONResponse({"error": "Please enter a topic to explain."}, status_code=400)

    client = _get_gemini_client(str(body.get("api_key", "")), str(body.get("model", DEFAULT_GEMINI_MODEL)))
    if client is None:
        t_vec = _get_embedder().encode_query(topic)
        t_sources = _ACTIVE_STORE.search(t_vec, top_k=3)
        explanation = offline_explain_topic(topic, t_sources)
        mode = "offline"
    else:
        explanation = explain_topic(client, topic, _ACTIVE_PDF.full_text)
        mode = "gemini"
    return JSONResponse({"explanation": explanation, "mode": mode})


async def api_flashcards(request: Request):
    if _ACTIVE_PDF is None or not _ACTIVE_PDF.full_text:
        return JSONResponse({"error": "Please upload a PDF or load sample notes first."}, status_code=400)
    body = await request.json()
    num_cards = int(body.get("num_cards", 8))
    client = _get_gemini_client(str(body.get("api_key", "")), str(body.get("model", DEFAULT_GEMINI_MODEL)))
    try:
        if client is None:
            cards = offline_generate_flashcards(_ACTIVE_PDF.full_text, num_cards=num_cards)
            mode = "offline"
        else:
            cards = generate_flashcards(client, _ACTIVE_PDF.full_text, num_cards=num_cards)
            mode = "gemini"
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return JSONResponse({"cards": [asdict(c) for c in cards], "mode": mode})


async def api_flashcard_mark(request: Request):
    body = await request.json()
    mastered = bool(body.get("mastered", False))
    _get_history_store().record_flashcard(mastered=mastered)
    return JSONResponse({"ok": True})


async def api_quiz(request: Request):
    if _ACTIVE_PDF is None or not _ACTIVE_PDF.full_text:
        return JSONResponse({"error": "Please upload a PDF or load sample notes first."}, status_code=400)
    body = await request.json()
    num_q = int(body.get("num_questions", 5))
    focus = str(body.get("focus_topic", "")).strip()
    client = _get_gemini_client(str(body.get("api_key", "")), str(body.get("model", DEFAULT_GEMINI_MODEL)))
    try:
        if client is None:
            questions = offline_generate_quiz(_ACTIVE_PDF.full_text, num_questions=num_q, focus_topic=focus)
            mode = "offline"
        else:
            questions = generate_quiz(client, _ACTIVE_PDF.full_text, num_questions=num_q, focus_topic=focus)
            mode = "gemini"
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return JSONResponse({"questions": [asdict(q) for q in questions], "mode": mode})


async def api_quiz_submit(request: Request):
    body = await request.json()
    results = body.get("results", [])
    batch = [(str(item["topic"]), bool(item["is_correct"])) for item in results]
    tracker = _get_progress_tracker()
    tracker.record_answers(batch)
    return JSONResponse({"ok": True, "overall_accuracy": tracker.overall_accuracy()})


async def api_focus(request: Request):
    body = await request.json()
    mins = int(body.get("minutes", 25))
    _get_history_store().record_focus_minutes(mins)
    return JSONResponse({"ok": True})


async def api_clear_history(request: Request):
    _get_history_store().clear_all()
    return JSONResponse({"ok": True})


async def api_reset_progress(request: Request):
    _get_progress_tracker().clear()
    return JSONResponse({"ok": True})


routes = [
    Route("/", index_page),
    Route("/api/state", api_state),
    Route("/api/auth/login", api_login, methods=["POST"]),
    Route("/api/auth/logout", api_logout, methods=["POST"]),
    Route("/api/settings/apikey", api_save_apikey, methods=["POST"]),
    Route("/api/upload", api_upload_pdf, methods=["POST"]),
    Route("/api/load-sample", api_load_sample, methods=["POST"]),
    Route("/api/ask", api_ask, methods=["POST"]),
    Route("/api/notes", api_notes, methods=["POST"]),
    Route("/api/explain", api_explain, methods=["POST"]),
    Route("/api/flashcards", api_flashcards, methods=["POST"]),
    Route("/api/flashcards/mark", api_flashcard_mark, methods=["POST"]),
    Route("/api/quiz", api_quiz, methods=["POST"]),
    Route("/api/quiz/submit", api_quiz_submit, methods=["POST"]),
    Route("/api/focus", api_focus, methods=["POST"]),
    Route("/api/history/clear", api_clear_history, methods=["POST"]),
    Route("/api/progress/reset", api_reset_progress, methods=["POST"]),
    Mount("/static", app=StaticFiles(directory=STATIC_DIR), name="static"),
]

app = Starlette(routes=routes)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8501)
