"""Reliability primitives for AI agents that call real tools.

Retry budgets, circuit breakers, idempotent execution, and an append-only
audit log. Standard library only.
"""

from .audit import AuditLog, AuditRecord
from .checks import (
    CheckReport,
    CheckResult,
    check_budget,
    check_field_types,
    check_max_steps,
    check_required_fields,
    check_tool_permissions,
    run_checks,
)
from .breaker import CircuitBreaker, CircuitOpenError
from .idempotency import IdempotencyStore, idempotent
from .retry import RetryBudget, RetryExhausted, retry_with_budget

__all__ = [
    "AuditLog",
    "CheckReport",
    "CheckResult",
    "check_budget",
    "check_field_types",
    "check_max_steps",
    "check_required_fields",
    "check_tool_permissions",
    "run_checks",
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
