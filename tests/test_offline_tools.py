"""Unit tests for the free offline fallback tools (no API key required)."""

from src.chunker import TextChunk
from src.offline_tools import (
    offline_answer_question,
    offline_explain_topic,
    offline_generate_notes,
    offline_generate_quiz,
)
from src.vector_store import SearchResult


SAMPLE_TEXT = (
    "Machine learning is a subset of artificial intelligence that enables systems to learn from data. "
    "Supervised learning uses labeled datasets to train algorithms to classify data or predict outcomes. "
    "Unsupervised learning discovers hidden patterns or groupings in unlabeled data without human intervention. "
    "Backpropagation is an algorithm used to train neural networks by computing gradients of the loss function. "
    "Overfitting occurs when a statistical model fits too closely to its training data and fails to generalize. "
    "Cross-validation is a resampling procedure used to evaluate machine learning models on limited data samples."
)


def test_offline_answer_question_with_sources():
    sources = [
        SearchResult(
            chunk=TextChunk(
                chunk_id=0,
                page_number=2,
                text="Backpropagation is an algorithm used to train neural networks by computing gradients.",
            ),
            score=0.88,
        )
    ]
    ans = offline_answer_question("What is backpropagation?", sources)
    assert "Page 2" in ans
    assert "Backpropagation" in ans
    assert "Free Offline Mode" in ans


def test_offline_generate_notes_short_and_detailed():
    short_notes = offline_generate_notes(SAMPLE_TEXT, style="short")
    detailed_notes = offline_generate_notes(SAMPLE_TEXT, style="detailed")
    assert "Study Notes" in short_notes
    assert "Key Takeaways" in short_notes
    assert "Detailed" in detailed_notes


def test_offline_explain_topic():
    sources = [
        SearchResult(
            chunk=TextChunk(
                chunk_id=1,
                page_number=4,
                text="Overfitting occurs when a model memorizes training data instead of generalizing.",
            ),
            score=0.91,
        )
    ]
    out = offline_explain_topic("Overfitting", sources)
    assert "Overfitting" in out
    assert "Page 4" in out


def test_offline_generate_quiz_creates_valid_mcqs():
    questions = offline_generate_quiz(SAMPLE_TEXT, num_questions=3, focus_topic="learning")
    assert len(questions) == 3
    for q in questions:
        assert "______" in q.question
        assert len(q.options) == 4
        assert 0 <= q.correct_index < 4
        assert q.explanation
