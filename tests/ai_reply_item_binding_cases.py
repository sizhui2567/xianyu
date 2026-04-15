import sqlite3
import threading

from app.services.ai_reply_engine import AIReplyEngine
from app.services import ai_reply_engine as ai_reply_engine_module


def _build_in_memory_conversation_db():
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE ai_conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cookie_id TEXT NOT NULL,
            chat_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            item_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            intent TEXT,
            bargain_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    return conn


def test_conversation_context_is_isolated_by_item_id(monkeypatch):
    conn = _build_in_memory_conversation_db()
    monkeypatch.setattr(ai_reply_engine_module.db_manager, "conn", conn)
    monkeypatch.setattr(ai_reply_engine_module.db_manager, "lock", threading.Lock())

    engine = AIReplyEngine()
    cookie_id = "cookie_1"
    chat_id = "chat_1"
    user_id = "buyer_1"

    engine.save_conversation(chat_id, cookie_id, user_id, "item_hangzhou", "user", "hangzhou project")
    engine.save_conversation(chat_id, cookie_id, user_id, "item_hangzhou", "assistant", "hangzhou reply")
    engine.save_conversation(chat_id, cookie_id, user_id, "item_shanghai", "user", "shanghai project")

    context = engine.get_conversation_context(chat_id, cookie_id, item_id="item_shanghai")

    assert len(context) == 1
    assert context[0]["content"] == "shanghai project"


def test_recent_messages_and_rounds_are_isolated_by_item_id(monkeypatch):
    conn = _build_in_memory_conversation_db()
    monkeypatch.setattr(ai_reply_engine_module.db_manager, "conn", conn)
    monkeypatch.setattr(ai_reply_engine_module.db_manager, "lock", threading.Lock())

    engine = AIReplyEngine()
    cookie_id = "cookie_2"
    chat_id = "chat_2"
    user_id = "buyer_2"

    engine.save_conversation(chat_id, cookie_id, user_id, "item_a", "user", "A1")
    engine.save_conversation(chat_id, cookie_id, user_id, "item_a", "user", "A2")
    engine.save_conversation(chat_id, cookie_id, user_id, "item_b", "user", "B1")

    recent_item_b = engine._get_recent_user_messages(chat_id, cookie_id, item_id="item_b", seconds=60)
    rounds_item_a = engine.get_conversation_rounds(chat_id, cookie_id, item_id="item_a")

    assert [m["content"] for m in recent_item_b] == ["B1"]
    assert rounds_item_a == 2
