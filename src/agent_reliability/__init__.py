"""Reliability primitives for AI agents that call real tools.

Retry budgets, circuit breakers, idempotent execution, and an append-only
audit log. Standard library only.
"""

from .audit import AuditLog, AuditRecord
from .breaker import CircuitBreaker, CircuitOpenError
from .idempotency import IdempotencyStore, idempotent
from .retry import RetryBudget, RetryExhausted, retry_with_budget

__all__ = [
    "AuditLog",
    "AuditRecord",
    "CircuitBreaker",
    "CircuitOpenError",
    "IdempotencyStore",
    "RetryBudget",
    "RetryExhausted",
    "idempotent",
    "retry_with_budget",
]

__version__ = "0.1.0"
