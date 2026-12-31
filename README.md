# agent-reliability-kit

Reliability primitives for AI agents that call real tools — in plain Python, standard library only.

Agents retry, tools fail, and side effects do not undo themselves. This kit is the small set of guardrails I kept re-deriving while building agent automation:

| Primitive | Problem it solves |
|---|---|
| **Retry budget** | A fixed "retry 3 times" multiplies load against a dependency that is already failing. A budget caps retries as a fraction of recent requests, so retries shrink when the downstream can least afford them. |
| **Circuit breaker** | Stop queueing calls behind a dead tool. Fail fast, then probe with one trial call after a cooldown. |
| **Idempotent execution** | The agent will call `send_email` twice. Key the call, store the first result, replay it for duplicates instead of re-executing. |
| **Deterministic checks** | Schema, tool-permission, budget, and step-cap checks that run exactly, before any LLM-judge scoring. Most agent failures are boring and checkable. |
| **Audit log** | Before an agent gets more autonomy it needs a record: who called what, with which arguments (hashed, not raw), outcome, and latency. Append-only JSONL. |

## Quick start

```python
from agent_reliability import (
    CircuitBreaker, IdempotencyStore, RetryBudget, retry_with_budget,
)
from agent_reliability.idempotency import make_key

budget = RetryBudget(ratio=0.1)          # retries <= ~10% of recent requests
breaker = CircuitBreaker(failure_threshold=5, reset_timeout=30)
store = IdempotencyStore()

def send_email(to: str, subject: str) -> dict:
    ...  # your real tool call

def safe_send(to: str, subject: str) -> dict:
    key = make_key("send_email", {"to": to, "subject": subject})
    result, _executed = store.get_or_run(
        key,
        lambda: retry_with_budget(
            lambda: breaker.call(lambda: send_email(to, subject)),
            budget=budget,
        ),
    )
    return result
```

Run the demo, which fails on purpose and recovers:

```bash
PYTHONPATH=src python3 examples/flaky_tool_demo.py
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## Design notes

- **Full jitter** on backoff, so a fleet of agents does not retry in lockstep.
- **Budgets over counts.** Attempt caps bound one call; budgets bound the fleet's added load.
- **Hashes in the audit log, not raw arguments.** You can prove what was called without storing secrets in a log file.
- **In-memory stores are examples.** `IdempotencyStore` is thread-safe and local; swap in Redis or DynamoDB (with TTLs) for production. The interface is the point.

## Roadmap

- [x] Deterministic eval checks (schema, budget, permission) before any LLM-judge scoring
- [ ] Per-tool budgets and breaker metrics (Prometheus text format)
- [ ] Async variants

## License

MIT
