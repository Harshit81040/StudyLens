"""Unit tests for study tools JSON parsing and prompt helpers."""

import pytest
from src.study_tools import parse_quiz_json


def test_parse_quiz_json_with_markdown_fences():
    raw = """```json
    [
      {
        "question": "What does FAISS stand for?",
        "options": [
          "Facebook AI Similarity Search",
          "Fast AI SQL Index",
          "File Array Search System",
          "None"
        ],
        "correct_index": 0,
        "explanation": "FAISS is Facebook AI Similarity Search.",
        "topic": "Vector Search"
      }
    ]
    ```"""

    questions = parse_quiz_json(raw)
    assert len(questions) == 1
    assert questions[0].correct_index == 0
    assert questions[0].topic == "Vector Search"


def test_parse_quiz_json_out_of_bounds_raises():
    raw = '[{"question": "Q?", "options": ["A", "B"], "correct_index": 3}]'
    with pytest.raises(ValueError, match="out of bounds"):
        parse_quiz_json(raw)
