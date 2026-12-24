"""Automatic notes generation, topic explanation, and MCQ quiz tools."""

from dataclasses import dataclass
import json
import re

from src.rag_engine import GeminiStudyClient


@dataclass(frozen=True)
class QuizQuestion:
    """Single multiple-choice question with explanation and topic tag."""

    question: str
    options: list[str]
    correct_index: int
    explanation: str
    topic: str


@dataclass(frozen=True)
class Flashcard:
    """Active-recall flashcard with front prompt, back answer, and topic."""

    front: str
    back: str
    topic: str


def generate_notes(
    client: GeminiStudyClient,
    context_text: str,
    style: str = "short",
) -> str:
    """Generate structured study notes ('short', 'detailed', or 'cheat_sheet') from text."""
    if not context_text.strip():
        raise ValueError("Study material text is empty.")

    if style == "short":
        instruction = "Create concise bullet-point revision notes with key definitions and takeaways."
    elif style == "cheat_sheet":
        instruction = (
            "Create an exam-ready 1-page Cheat Sheet with key formulas, definitions, "
            "important terms, and quick memory hooks in Markdown tables/bullets."
        )
    else:
        instruction = (
            "Create comprehensive, well-structured study notes with headings, key concepts, "
            "examples, and summary."
        )
    prompt = (
        f"You are StudyLens, an expert academic tutor.\n{instruction}\n"
        "Use Markdown formatting.\n\n"
        f"### Study Material:\n{context_text[:18000]}\n\n### Notes:"
    )
    return client.generate_text(prompt)


def explain_topic(
    client: GeminiStudyClient,
    topic: str,
    context_text: str,
) -> str:
    """Explain a difficult topic in simple, intuitive language."""
    if not topic.strip():
        raise ValueError("Please enter a topic to explain.")

    prompt = (
        "You are StudyLens, a friendly tutor who explains difficult concepts simply.\n"
        "Explain the requested topic in clear, beginner-friendly language using an analogy "
        "if helpful, grounded in the provided study material.\n\n"
        f"### Topic:\n{topic.strip()}\n\n"
        f"### Study Material:\n{context_text[:12000]}\n\n"
        "### Simple Explanation:"
    )
    return client.generate_text(prompt)


def parse_quiz_json(raw_text: str) -> list[QuizQuestion]:
    """Parse Gemini's JSON quiz output, stripping markdown code fences if present."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(.*?)```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    data = json.loads(cleaned)
    if not isinstance(data, list):
        raise ValueError("Quiz JSON must be a list of questions.")

    questions: list[QuizQuestion] = []
    for item in data:
        options = [str(opt) for opt in item["options"]]
        correct_idx = int(item["correct_index"])
        if not (0 <= correct_idx < len(options)):
            raise ValueError("correct_index is out of bounds for options.")
        questions.append(
            QuizQuestion(
                question=str(item["question"]),
                options=options,
                correct_index=correct_idx,
                explanation=str(item.get("explanation", "")),
                topic=str(item.get("topic", "General")),
            )
        )
    return questions


def generate_quiz(
    client: GeminiStudyClient,
    context_text: str,
    num_questions: int = 5,
    focus_topic: str = "",
) -> list[QuizQuestion]:
    """Generate interactive MCQs grounded in the study material."""
    if not context_text.strip():
        raise ValueError("Study material text is empty.")

    topic_hint = (
        f"Focus especially on the topic: {focus_topic.strip()}."
        if focus_topic.strip()
        else "Cover the most important concepts in the material."
    )
    prompt = (
        f"Generate exactly {num_questions} multiple-choice questions (4 options each) "
        f"based ONLY on the study material below. {topic_hint}\n"
        "Return ONLY a valid JSON array (no extra text) where each object has keys:\n"
        '- "question": string\n'
        '- "options": array of 4 strings\n'
        '- "correct_index": integer (0, 1, 2, or 3)\n'
        '- "explanation": short string explaining why the answer is right\n'
        '- "topic": short 1-3 word topic name\n\n'
        f"### Study Material:\n{context_text[:15000]}"
    )
    raw = client.generate_text(prompt)
    return parse_quiz_json(raw)


def generate_flashcards(
    client: GeminiStudyClient,
    context_text: str,
    num_cards: int = 8,
) -> list[Flashcard]:
    """Generate active-recall flashcards grounded in the study material."""
    if not context_text.strip():
        raise ValueError("Study material text is empty.")

    prompt = (
        f"Generate exactly {num_cards} active-recall flashcards based ONLY on the study material below.\n"
        "Return ONLY a valid JSON array (no extra text) where each object has keys:\n"
        '- "front": concise question or concept name\n'
        '- "back": clear, accurate answer or definition\n'
        '- "topic": short 1-3 word topic tag\n\n'
        f"### Study Material:\n{context_text[:15000]}"
    )
    raw = client.generate_text(prompt).strip()
    fence_match = re.search(r"```(?:json)?\s*(.*?)```", raw, flags=re.DOTALL)
    if fence_match:
        raw = fence_match.group(1).strip()

    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Flashcards JSON must be a list.")

    return [
        Flashcard(
            front=str(item["front"]),
            back=str(item["back"]),
            topic=str(item.get("topic", "General")),
        )
        for item in data
    ]
