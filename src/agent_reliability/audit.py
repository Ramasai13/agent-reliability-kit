"""Append-only audit log for agent tool calls.

Before an agent gets more autonomy it needs identity, permissions, and a
record of what it did. This is the record: one JSON line per call, with
who, what, arguments hash (not raw secrets), outcome, and latency.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class AuditRecord:
    agent_id: str
    tool: str
    arguments_hash: str
    outcome: str  # "ok" | "error" | "replayed" | "rejected"
    latency_ms: float
    timestamp: float = field(default_factory=time.time)
    detail: str = ""


def hash_arguments(arguments: dict) -> str:
    payload = json.dumps(arguments, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


class AuditLog:
    """Append-only JSONL log. Records are never mutated or deleted here."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def record(self, record: AuditRecord) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(record)) + "\n")

    def read_all(self) -> list[AuditRecord]:
        if not self.path.exists():
            return []
        return [
            AuditRecord(**json.loads(line))
            for line in self.path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
