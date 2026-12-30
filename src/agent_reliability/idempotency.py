"""Idempotent tool execution.

Agents retry. Tools with side effects (send, charge, provision) must not
run twice for the same logical request. Key each call, store the first
result, and replay it for duplicates instead of re-executing.
"""

from __future__ import annotations

import hashlib
import json
import threading
from typing import Any, Callable


def make_key(tool: str, arguments: dict[str, Any]) -> str:
    """Stable key for a tool call: same tool + same args = same key."""
    payload = json.dumps({"tool": tool, "arguments": arguments}, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


class IdempotencyStore:
    """Thread-safe in-memory store. Swap for Redis/DynamoDB in production."""

    def __init__(self) -> None:
        self._results: dict[str, Any] = {}
        self._lock = threading.Lock()

    def get_or_run(self, key: str, fn: Callable[[], Any]) -> tuple[Any, bool]:
        """Return (result, executed). Duplicates replay, they do not re-run."""
        with self._lock:
            if key in self._results:
                return self._results[key], False
            result = fn()
            self._results[key] = result
            return result, True


def idempotent(store: IdempotencyStore, tool: str, arguments: dict[str, Any]):
    """Decorator form: ``@idempotent(store, "send_email", {...})``."""

    def wrap(fn: Callable[[], Any]) -> Callable[[], Any]:
        def run() -> Any:
            result, _ = store.get_or_run(make_key(tool, arguments), fn)
            return result

        return run

    return wrap
