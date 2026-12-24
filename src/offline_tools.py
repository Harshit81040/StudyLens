"""Free, offline fallback tools (no API key required) using local NLP + FAISS."""

from collections import Counter
import random
import re

from src.study_tools import Flashcard, QuizQuestion
from src.vector_store import SearchResult

_STOPWORDS = {
    "about", "above", "after", "again", "against", "because", "before", "being",
    "below", "between", "could", "doing", "during", "every", "first", "found",
    "further", "having", "however", "important", "including", "into", "itself",
    "large", "many", "might", "more", "most", "much", "must", "neither", "never",
    "other", "others", "should", "since", "small", "some", "such", "than",
    "that", "their", "them", "then", "there", "these", "they", "this", "those",
    "though", "through", "under", "until", "using", "very", "what", "when",
    "where", "which", "while", "with", "within", "without", "would", "your",
}

_DEFINITION_MARKERS = (
    " is ",
    " are ",
    " refers to ",
    " defined as ",
    " means ",
    " consists of ",
    " known as ",
    ":",
)


def _split_sentences(text: str) -> list[str]:
    """Split text into clean, readable sentences."""
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    raw_sentences = re.split(r"(?<=[.!?])\s+", normalized)
    return [s.strip() for s in raw_sentences if len(s.split()) >= 6]


def _score_sentence(sentence: str, query_terms: set[str] | None = None) -> float:
    """Score a sentence by informativeness and optional query term overlap."""
    lower = sentence.lower()
    words = sentence.split()
    score = 0.0

    if 8 <= len(words) <= 35:
        score += 2.0
    if any(marker in lower for marker in _DEFINITION_MARKERS):
        score += 2.5
    if query_terms:
        sent_words = set(re.findall(r"[a-zA-Z]{3,}", lower))
        overlap = len(sent_words & query_terms)
        score += overlap * 3.0
    return score


def offline_answer_question(question: str, sources: list[SearchResult]) -> str:
    """Build a grounded answer from FAISS-retrieved PDF excerpts without an API key."""
    if not question.strip():
        raise ValueError("Question cannot be empty.")
    if not sources:
        return "No relevant content was found in the uploaded PDF."

    query_terms = {
        w for w in re.findall(r"[a-zA-Z]{3,}", question.lower()) if w not in _STOPWORDS
    }

    ranked_points: list[tuple[float, int, str]] = []
    seen: set[str] = set()
    for res in sources:
        for sent in _split_sentences(res.chunk.text):
            if sent in seen:
                continue
            seen.add(sent)
            score = _score_sentence(sent, query_terms) + res.score * 2.0
            ranked_points.append((score, res.chunk.page_number, sent))

    ranked_points.sort(key=lambda item: item[0], reverse=True)
    top_points = ranked_points[:4]

    if not top_points:
        top_res = sources[0]
        body = f"**Page {top_res.chunk.page_number}:** {top_res.chunk.text[:500]}"
    else:
        lines = [
            f"- **Page {page}:** {sent}"
            for _, page, sent in top_points
        ]
        body = "\n".join(lines)

    return (
        "### 📖 Relevant Answers from Your PDF (Free Offline Mode)\n\n"
        f"{body}\n\n"
        "> 💡 *Running in **Free Offline Mode** (no API key needed). "
        "Add a free Gemini API key in the sidebar for full AI-written answers.*"
    )


def offline_generate_notes(context_text: str, style: str = "short") -> str:
    """Generate extractive Markdown study notes from PDF text without an API key."""
    if not context_text.strip():
        raise ValueError("Study material text is empty.")

    sentences = _split_sentences(context_text[:25000])
    if not sentences:
        return "### 📝 Study Notes (Offline Mode)\n\n" + context_text[:1500]

    scored = [
        (idx, _score_sentence(sent), sent) for idx, sent in enumerate(sentences)
    ]
    limit = 8 if style == "short" else (12 if style == "cheat_sheet" else 16)
    top_indices = {
        idx for idx, _, _ in sorted(scored, key=lambda x: x[1], reverse=True)[:limit]
    }
    selected = [sent for idx, sent in enumerate(sentences) if idx in top_indices]

    words = [
        w for w in re.findall(r"\b[A-Za-z][a-zA-Z]{4,}\b", context_text[:25000])
        if w.lower() not in _STOPWORDS
    ]
    top_terms = [term for term, _ in Counter(words).most_common(8)]

    label_map = {
        "short": "Quick Revision",
        "cheat_sheet": "Exam Cheat Sheet",
        "detailed": "Detailed Guide",
    }
    notes_parts = [
        f"### 📝 Study Notes ({label_map.get(style, 'Revision')} · Offline Mode)",
    ]
    if top_terms:
        notes_parts.append("**Key Terms:** " + ", ".join(f"`{t}`" for t in top_terms))

    notes_parts.append("#### Key Takeaways")
    notes_parts.extend(f"- {sent}" for sent in selected)
    notes_parts.append(
        "\n> 💡 *Generated in **Free Offline Mode**. Add a free Gemini API key in the sidebar for AI-rewritten summaries.*"
    )
    return "\n\n".join(notes_parts[:2]) + "\n\n" + "\n".join(notes_parts[2:])


def offline_explain_topic(topic: str, sources: list[SearchResult]) -> str:
    """Explain a topic using the best matching PDF excerpts without an API key."""
    if not topic.strip():
        raise ValueError("Please enter a topic to explain.")
    if not sources:
        return f"Could not find information about **{topic}** in the uploaded PDF."

    lines = [
        f"**Page {res.chunk.page_number}** (Relevance: `{res.score:.2f}`):\n> {res.chunk.text}"
        for res in sources[:3]
    ]
    return (
        f"### 💡 What Your Notes Say About: *{topic.strip()}*\n\n"
        + "\n\n".join(lines)
        + "\n\n> 💡 *Running in **Free Offline Mode**. Add a free Gemini API key for simplified analogies.*"
    )


def offline_generate_quiz(
    context_text: str,
    num_questions: int = 5,
    focus_topic: str = "",
) -> list[QuizQuestion]:
    """Generate fill-in-the-blank MCQs from PDF sentences without an API key."""
    if not context_text.strip():
        raise ValueError("Study material text is empty.")

    sentences = _split_sentences(context_text[:20000])
    topic_terms = {
        w for w in re.findall(r"[a-zA-Z]{3,}", focus_topic.lower()) if w not in _STOPWORDS
    }

    if topic_terms:
        sentences.sort(
            key=lambda s: _score_sentence(s, topic_terms),
            reverse=True,
        )

    all_terms = list(
        {
            w
            for w in re.findall(r"\b[A-Za-z][a-zA-Z]{4,}\b", context_text[:20000])
            if w.lower() not in _STOPWORDS
        }
    )
    if len(all_terms) < 4:
        raise ValueError("Not enough distinct terms in the PDF to generate a quiz.")

    rng = random.Random(42)
    questions: list[QuizQuestion] = []
    used_answers: set[str] = set()

    for sent in sentences:
        if len(questions) >= num_questions:
            break
        words = re.findall(r"\b[A-Za-z][a-zA-Z]{4,}\b", sent)
        candidates = [
            w for w in words if w.lower() not in _STOPWORDS and w.lower() not in used_answers
        ]
        if not candidates:
            continue

        # Prefer longer / capitalized domain words as the target blank
        candidates.sort(key=lambda w: (w[0].isupper(), len(w)), reverse=True)
        answer = candidates[0]

        distractor_pool = [t for t in all_terms if t.lower() != answer.lower()]
        if len(distractor_pool) < 3:
            continue
        distractors = rng.sample(distractor_pool, 3)

        options = distractors + [answer]
        rng.shuffle(options)
        correct_index = options.index(answer)

        blanked = re.sub(rf"\b{re.escape(answer)}\b", "______", sent, count=1)
        if "______" not in blanked:
            continue

        used_answers.add(answer.lower())
        questions.append(
            QuizQuestion(
                question=f"Fill in the blank: {blanked}",
                options=options,
                correct_index=correct_index,
                explanation=f'From your study material: "{sent}"',
                topic=focus_topic.strip() or "Key Concepts",
            )
        )

    if not questions:
        raise ValueError("Could not extract enough quiz questions from this PDF.")
    return questions


def offline_generate_flashcards(
    context_text: str,
    num_cards: int = 8,
) -> list[Flashcard]:
    """Generate active-recall flashcards from definition/key sentences without an API key."""
    if not context_text.strip():
        raise ValueError("Study material text is empty.")

    sentences = _split_sentences(context_text[:20000])
    scored = sorted(
        sentences,
        key=lambda s: _score_sentence(s),
        reverse=True,
    )

    cards: list[Flashcard] = []
    used_fronts: set[str] = set()
    for sent in scored:
        if len(cards) >= num_cards:
            break
        # Try splitting on definition markers for clean Front -> Back cards
        front = ""
        back = sent
        for marker in (" is defined as ", " refers to ", " means ", " is ", " are ", ": "):
            if marker in sent:
                left, right = sent.split(marker, 1)
                if 2 <= len(left.split()) <= 8 and len(right.split()) >= 4:
                    front = f"What {marker.strip()} {left.strip()}?" if marker == " is " else f"Define: {left.strip()}"
                    back = sent
                    break
        if not front:
            words = [
                w for w in re.findall(r"\b[A-Za-z][a-zA-Z]{4,}\b", sent)
                if w.lower() not in _STOPWORDS
            ]
            if not words:
                continue
            key_term = max(words, key=len)
            front = f"Explain the role of '{key_term}' in this context"
        if front.lower() in used_fronts:
            continue
        used_fronts.add(front.lower())
        cards.append(Flashcard(front=front, back=back, topic="Key Concept"))

    if not cards:
        raise ValueError("Could not extract enough concepts for flashcards.")
    return cards


def offline_suggested_questions(context_text: str, count: int = 4) -> list[str]:
    """Generate starter questions from top terms in the uploaded PDF."""
    if not context_text.strip():
        return []
    words = [
        w
        for w in re.findall(r"\b[A-Z][a-zA-Z]{3,}\b", context_text[:15000])
        if w.lower() not in _STOPWORDS
    ]
    top_terms = [term for term, _ in Counter(words).most_common(count)]
    if not top_terms:
        return [
            "What are the main concepts covered in this document?",
            "Summarize the key takeaways from this chapter.",
        ]
    return [f"What does the document say about {term}?" for term in top_terms]
