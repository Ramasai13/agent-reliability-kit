"""Demo: a flaky tool, called twice by an agent, executed once."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_reliability import IdempotencyStore, RetryBudget, retry_with_budget
from agent_reliability.idempotency import make_key

attempts = {"n": 0}


def flaky_send(to: str, subject: str) -> dict:
    attempts["n"] += 1
    if attempts["n"] < 3:
        raise ConnectionError("provider blip")
    return {"message_id": "msg-123", "to": to, "subject": subject}


def main() -> None:
    store = IdempotencyStore()
    budget = RetryBudget(ratio=0.5, min_retries=5)
    args = {"to": "a@example.com", "subject": "hello"}
    key = make_key("send_email", args)

    for call in (1, 2):  # agent retries the whole logical request
        result, executed = store.get_or_run(
            key,
            lambda: retry_with_budget(
                lambda: flaky_send(**args), budget=budget, base_delay=0.01
            ),
        )
        print(f"call {call}: result={result} executed={executed}")
    print(f"underlying tool attempts: {attempts['n']} (2 failures + 1 success, no duplicate send)")


if __name__ == "__main__":
    main()
