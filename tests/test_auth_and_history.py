"""Unit tests for authentication and persistent history store."""

from src.auth import create_local_user, get_google_auth_url, is_google_oauth_configured
from src.history_store import HistoryStore


def test_create_local_user_sanitizes_id():
    user = create_local_user("Harshit", "Harshit.Test@gmail.com")
    assert user.name == "Harshit"
    assert user.email == "harshit.test@gmail.com"
    assert "@" not in user.user_id
    assert user.provider == "local"


def test_google_oauth_url_generation(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "demo-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "demo-secret")
    assert is_google_oauth_configured() is True
    url = get_google_auth_url("http://localhost:8501")
    assert "accounts.google.com" in url
    assert "demo-client-id" in url


def test_history_store_persists_chats_notes_and_stats(tmp_path):
    store = HistoryStore(user_id="test_user", base_dir=tmp_path)
    store.add_chat("notes.pdf", "What is AI?", "AI is...", "offline")
    store.add_note("notes.pdf", "short", "# Notes")
    store.record_focus_minutes(25)
    store.record_flashcard(mastered=True)

    reloaded = HistoryStore(user_id="test_user", base_dir=tmp_path)
    assert len(reloaded.data.chats) == 1
    assert reloaded.data.chats[0].question == "What is AI?"
    assert len(reloaded.data.notes) == 1
    assert reloaded.data.stats.total_focus_minutes == 25
    assert reloaded.data.stats.flashcards_mastered == 1
