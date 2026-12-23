"""Quiz performance tracking and weak-topic analytics using Pandas."""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import pandas as pd


@dataclass(frozen=True)
class QuizAttemptRecord:
    """Single answered quiz question record."""

    topic: str
    is_correct: bool
    timestamp: str


class ProgressTracker:
    """Tracks quiz results and identifies weak topics (< threshold accuracy)."""

    def __init__(self, storage_path: Path | None = None) -> None:
        self.storage_path = storage_path
        self._records: list[QuizAttemptRecord] = []
        if storage_path and storage_path.exists():
            self._load()

    @property
    def records(self) -> list[QuizAttemptRecord]:
        return list(self._records)

    def record_answers(self, topic_results: list[tuple[str, bool]]) -> None:
        """Record a batch of (topic, is_correct) quiz results."""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for topic, is_correct in topic_results:
            clean_topic = topic.strip() or "General"
            self._records.append(
                QuizAttemptRecord(
                    topic=clean_topic,
                    is_correct=bool(is_correct),
                    timestamp=now,
                )
            )
        if self.storage_path:
            self._save()

    def clear(self) -> None:
        """Reset all tracked progress."""
        self._records.clear()
        if self.storage_path and self.storage_path.exists():
            self.storage_path.unlink()

    def topic_summary(self) -> pd.DataFrame:
        """Aggregate attempts, correct count, and accuracy (%) per topic."""
        if not self._records:
            return pd.DataFrame(
                columns=["Topic", "Attempts", "Correct", "Accuracy (%)"]
            )

        df = pd.DataFrame([asdict(r) for r in self._records])
        grouped = (
            df.groupby("topic", as_index=False)
            .agg(
                Attempts=("is_correct", "count"),
                Correct=("is_correct", "sum"),
            )
        )
        grouped["Accuracy (%)"] = (
            (grouped["Correct"] / grouped["Attempts"]) * 100.0
        ).round(1)
        grouped = grouped.rename(columns={"topic": "Topic"}).sort_values(
            by="Accuracy (%)", ascending=True
        )
        return grouped.reset_index(drop=True)

    def weak_topics(self, threshold: float = 70.0) -> list[str]:
        """Return topics whose accuracy is strictly below threshold (%)."""
        summary = self.topic_summary()
        if summary.empty:
            return []
        weak = summary[summary["Accuracy (%)"] < threshold]
        return weak["Topic"].tolist()

    def overall_accuracy(self) -> float:
        """Return overall percentage accuracy across all recorded answers."""
        if not self._records:
            return 0.0
        correct = sum(1 for r in self._records if r.is_correct)
        return round((correct / len(self._records)) * 100.0, 1)

    def _save(self) -> None:
        assert self.storage_path is not None
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(r) for r in self._records]
        self.storage_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _load(self) -> None:
        assert self.storage_path is not None
        try:
            data = json.loads(self.storage_path.read_text(encoding="utf-8"))
            self._records = [QuizAttemptRecord(**item) for item in data]
        except Exception:
            self._records = []
