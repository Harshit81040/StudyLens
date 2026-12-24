"""Persistent per-user study history (Q&A, saved notes, flashcards, study time)."""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path


@dataclass
class ChatHistoryEntry:
    timestamp: str
    document: str
    question: str
    answer: str
    mode: str = "offline"


@dataclass
class SavedNoteEntry:
    timestamp: str
    document: str
    style: str
    content: str


@dataclass
class StudyStats:
    total_focus_minutes: int = 0
    flashcards_reviewed: int = 0
    flashcards_mastered: int = 0


@dataclass
class UserHistoryData:
    chats: list[ChatHistoryEntry] = field(default_factory=list)
    notes: list[SavedNoteEntry] = field(default_factory=list)
    stats: StudyStats = field(default_factory=StudyStats)


class HistoryStore:
    """Loads and saves per-user study history to JSON."""

    def __init__(self, user_id: str, base_dir: Path = Path("data/history")) -> None:
        self.user_id = user_id or "guest"
        self.file_path = base_dir / f"{self.user_id}.json"
        self.data = UserHistoryData()
        self._load()

    def _load(self) -> None:
        if not self.file_path.exists():
            return
        try:
            raw = json.loads(self.file_path.read_text(encoding="utf-8"))
            chats = [ChatHistoryEntry(**c) for c in raw.get("chats", [])]
            notes = [SavedNoteEntry(**n) for n in raw.get("notes", [])]
            stats_raw = raw.get("stats", {})
            stats = StudyStats(**stats_raw) if stats_raw else StudyStats()
            self.data = UserHistoryData(chats=chats, notes=notes, stats=stats)
        except Exception:
            self.data = UserHistoryData()

    def _save(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "chats": [asdict(c) for c in self.data.chats],
            "notes": [asdict(n) for n in self.data.notes],
            "stats": asdict(self.data.stats),
        }
        self.file_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def add_chat(self, document: str, question: str, answer: str, mode: str) -> None:
        self.data.chats.insert(
            0,
            ChatHistoryEntry(
                timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
                document=document,
                question=question,
                answer=answer,
                mode=mode,
            ),
        )
        self.data.chats = self.data.chats[:100]
        self._save()

    def add_note(self, document: str, style: str, content: str) -> None:
        self.data.notes.insert(
            0,
            SavedNoteEntry(
                timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
                document=document,
                style=style,
                content=content,
            ),
        )
        self.data.notes = self.data.notes[:50]
        self._save()

    def record_focus_minutes(self, minutes: int) -> None:
        self.data.stats.total_focus_minutes += max(0, minutes)
        self._save()

    def record_flashcard(self, mastered: bool) -> None:
        self.data.stats.flashcards_reviewed += 1
        if mastered:
            self.data.stats.flashcards_mastered += 1
        self._save()

    def clear_all(self) -> None:
        self.data = UserHistoryData()
        if self.file_path.exists():
            self.file_path.unlink()
