"""
AI-Powered Chatbot — Flask backend
-----------------------------------
Features:
- Multi-turn chat with OpenAI API
- Conversations + messages persisted in SQLite
- Searchable chat history
- REST API consumed by a simple HTML/JS frontend

Run locally:
    export OPENAI_API_KEY="sk-..."
    python app.py

Then open http://localhost:5000
"""

import os
import sqlite3
from datetime import datetime

from flask import Flask, request, jsonify, render_template, g
import ollama

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DB_PATH = os.environ.get("DB_PATH", "chatbot.db")
MODEL_NAME = os.environ.get("MODEL_NAME", "gemma2:2b")

app = Flask(__name__)


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL,          -- 'user' or 'assistant'
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations (id)
        )
        """
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Routes — pages
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Routes — API
# ---------------------------------------------------------------------------
@app.route("/api/conversations", methods=["GET"])
def list_conversations():
    db = get_db()
    rows = db.execute(
        "SELECT id, title, created_at FROM conversations ORDER BY id DESC"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/conversations", methods=["POST"])
def create_conversation():
    db = get_db()
    title = (request.json or {}).get("title", "New chat")
    now = datetime.utcnow().isoformat()
    cur = db.execute(
        "INSERT INTO conversations (title, created_at) VALUES (?, ?)", (title, now)
    )
    db.commit()
    return jsonify({"id": cur.lastrowid, "title": title, "created_at": now}), 201


@app.route("/api/conversations/<int:conv_id>/messages", methods=["GET"])
def get_messages(conv_id):
    db = get_db()
    rows = db.execute(
        "SELECT role, content, created_at FROM messages "
        "WHERE conversation_id = ? ORDER BY id ASC",
        (conv_id,),
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/chat", methods=["POST"])
def chat():
    """Send a user message, get an AI reply, persist both."""
    data = request.json or {}
    conv_id = data.get("conversation_id")
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "message is required"}), 400

    db = get_db()
    now = datetime.utcnow().isoformat()

    # Create a conversation on first message if none provided
    if not conv_id:
        title = user_message[:40] + ("..." if len(user_message) > 40 else "")
        cur = db.execute(
            "INSERT INTO conversations (title, created_at) VALUES (?, ?)",
            (title, now),
        )
        conv_id = cur.lastrowid
        db.commit()

    # Save user message
    db.execute(
        "INSERT INTO messages (conversation_id, role, content, created_at) "
        "VALUES (?, 'user', ?, ?)",
        (conv_id, user_message, now),
    )
    db.commit()

    # Build multi-turn history
    history_rows = db.execute(
        "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id ASC",
        (conv_id,),
    ).fetchall()

    messages = [{"role": r["role"], "content": r["content"]} for r in history_rows]

    # Call Ollama
    try:
        client = ollama.Client(host="http://host.docker.internal:11434")

        response = client.chat(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant."
                },
                *messages,
            ],
        )

        reply = response["message"]["content"]

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    # Save assistant reply
    now2 = datetime.utcnow().isoformat()

    db.execute(
        "INSERT INTO messages (conversation_id, role, content, created_at) "
        "VALUES (?, 'assistant', ?, ?)",
        (conv_id, reply, now2),
    )
    db.commit()

    return jsonify(
        {
            "conversation_id": conv_id,
            "reply": reply,
        }
    )

@app.route("/api/search", methods=["GET"])
def search_messages():
    """Wow feature: full-text-ish search across all saved chat history."""
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])

    db = get_db()
    rows = db.execute(
        """
        SELECT m.id, m.conversation_id, m.role, m.content, m.created_at,
               c.title AS conversation_title
        FROM messages m
        JOIN conversations c ON c.id = m.conversation_id
        WHERE m.content LIKE ?
        ORDER BY m.id DESC
        LIMIT 50
        """,
        (f"%{q}%",),
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
else:
    # also ensure DB exists when run under gunicorn
    init_db()
