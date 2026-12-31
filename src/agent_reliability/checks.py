"""Deterministic checks to run before any LLM-judge scoring.

An LLM judge is expensive, slow, and itself fallible. Most agent failures
that matter are boring and checkable exactly: a required field is missing,
a tool was called that the agent is not permitted to call, a run spent
more than its budget. Run these first; only send what passes to a judge.

Each check returns a ``CheckResult`` instead of raising, so a caller can
run every check and report all failures at once.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    detail: str = ""


@dataclass
class CheckReport:
    results: list[CheckResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.results)

    @property
    def failures(self) -> list[CheckResult]:
        return [r for r in self.results if not r.passed]

    def summary(self) -> str:
        if self.passed:
            return f"{len(self.results)}/{len(self.results)} checks passed"
        names = ", ".join(r.name for r in self.failures)
        return f"{len(self.failures)} of {len(self.results)} checks failed: {names}"


def check_required_fields(
    payload: Mapping[str, Any], required: Iterable[str]
) -> CheckResult:
    """Every required field present and not None/empty-string."""
    missing = [
        name
        for name in required
        if name not in payload or payload[name] is None or payload[name] == ""
    ]
    if missing:
        return CheckResult(
            "required_fields", False, f"missing or empty: {', '.join(missing)}"
        )
    return CheckResult("required_fields", True)


def check_field_types(
    payload: Mapping[str, Any], types: Mapping[str, type]
) -> CheckResult:
    """Fields that are present have the expected type (bool is not int)."""
    wrong = []
    for name, expected in types.items():
        if name not in payload:
            continue
        value = payload[name]
        # bool is a subclass of int; an agent returning true for a count
        # is a schema bug, not a number.
        if expected is int and isinstance(value, bool):
            wrong.append(name)
        elif not isinstance(value, expected):
            wrong.append(name)
    if wrong:
        return CheckResult("field_types", False, f"wrong type: {', '.join(wrong)}")
    return CheckResult("field_types", True)


def check_tool_permissions(
    called_tools: Iterable[str], allowed_tools: Iterable[str]
) -> CheckResult:
    """No tool outside the allowlist was called during the run."""
    allowed = set(allowed_tools)
    disallowed = sorted({t for t in called_tools if t not in allowed})
    if disallowed:
        return CheckResult(
            "tool_permissions", False, f"disallowed tools called: {', '.join(disallowed)}"
        )
    return CheckResult("tool_permissions", True)


def check_budget(spent: float, budget: float, *, unit: str = "USD") -> CheckResult:
    """Spend stayed within budget. Equality passes; overage is reported."""
    if budget < 0:
        raise ValueError("budget must be non-negative")
    if spent > budget:
        return CheckResult(
            "budget", False, f"spent {spent:.4f} {unit}, budget {budget:.4f} {unit}"
        )
    return CheckResult("budget", True)


def check_max_steps(steps: int, max_steps: int) -> CheckResult:
    """The run terminated within its step cap instead of looping."""
    if steps > max_steps:
        return CheckResult("max_steps", False, f"{steps} steps, cap {max_steps}")
    return CheckResult("max_steps", True)


def run_checks(*results: CheckResult) -> CheckReport:
    """Collect check results into a report. Order is preserved."""
    return CheckReport(list(results))
