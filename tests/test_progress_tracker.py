"""Unit tests for study progress tracker."""

from pathlib import Path
from src.progress_tracker import ProgressTracker


def test_progress_tracker_identifies_weak_topics(tmp_path: Path):
    storage = tmp_path / "progress.json"
    tracker = ProgressTracker(storage_path=storage)

    tracker.record_answers(
        [
            ("Embeddings", True),
            ("Embeddings", True),
            ("Backpropagation", False),
            ("Backpropagation", False),
            ("Backpropagation", True),
        ]
    )

    assert tracker.overall_accuracy() == 60.0
    assert tracker.weak_topics(threshold=70.0) == ["Backpropagation"]

    # Verify persistence across reload
    reloaded = ProgressTracker(storage_path=storage)
    assert len(reloaded.records) == 5
    assert reloaded.weak_topics(threshold=70.0) == ["Backpropagation"]
