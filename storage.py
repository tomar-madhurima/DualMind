"""
Persistent conversation storage using Supabase (Postgres).

Data model: an append-only message log (NOT one overwritten row per mode).
    table: "messages"
    columns:
        id         (bigint, identity primary key)
        mode       (text)     -- "Coach" or "Challenger"
        role       (text)     -- "user" or "assistant"
        content    (text)
        created_at (timestamptz, defaults to now())

Every message is inserted as its own row and is never deleted or
overwritten. Clearing the on-screen conversation (in app.py) only resets
what's displayed locally in that browser session -- it does NOT touch
Supabase. The full history is always still there in the database and will
reappear on the next fresh page load.
"""

import os
from supabase import create_client, Client

_client: Client = None


def _get_client() -> Client:
    """Create the Supabase client once and reuse it."""
    global _client
    if _client is not None:
        return _client

    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    if not url or not key:
        raise RuntimeError(
            "SUPABASE_URL and/or SUPABASE_KEY are not set. Add them to your "
            ".env file (see SETUP_LOCAL.md)."
        )

    _client = create_client(url, key)
    return _client


def load_history(mode: str) -> list:
    """Load every saved message for a mode, oldest first. Returns [] if none."""
    client = _get_client()
    result = (
        client.table("messages")
        .select("role, content")
        .eq("mode", mode)
        .order("id", desc=False)
        .execute()
    )
    return result.data or []


def append_message(mode: str, role: str, content: str) -> None:
    """Permanently store a single message. Never overwrites or deletes anything."""
    client = _get_client()
    client.table("messages").insert(
        {"mode": mode, "role": role, "content": content}
    ).execute()
