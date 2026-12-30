import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_reliability import (
    AuditLog,
    AuditRecord,
    CircuitBreaker,
    CircuitOpenError,
    IdempotencyStore,
    RetryBudget,
    retry_with_budget,
)
from agent_reliability.audit import hash_arguments
from agent_reliability.idempotency import make_key


class RetryTests(unittest.TestCase):
    def test_succeeds_after_transient_failures(self):
        calls = {"n": 0}

        def flaky():
            calls["n"] += 1
            if calls["n"] < 3:
                raise ConnectionError("downstream blip")
            return "ok"

        result = retry_with_budget(
            flaky, budget=RetryBudget(), sleep=lambda _: None, rand=lambda: 0.5
        )
        self.assertEqual(result, "ok")
        self.assertEqual(calls["n"], 3)

    def test_budget_stops_retries_under_sustained_failure(self):
        budget = RetryBudget(ratio=0.1, window=100, min_retries=2)
        for _ in range(50):
            budget.record_request()
        allowed = sum(1 for _ in range(20) if budget.allow_retry())
        self.assertLessEqual(allowed, 6)  # ~10% of window, not unlimited

    def test_last_exception_propagates_when_attempts_run_out(self):
        def always_down():
            raise TimeoutError("still down")

        with self.assertRaises(TimeoutError):
            retry_with_budget(
                always_down,
                budget=RetryBudget(min_retries=10),
                max_attempts=3,
                sleep=lambda _: None,
            )


class BreakerTests(unittest.TestCase):
    def test_opens_after_threshold_and_fails_fast(self):
        now = [0.0]
        breaker = CircuitBreaker(failure_threshold=2, reset_timeout=10, clock=lambda: now[0])

        def fail():
            raise RuntimeError("nope")

        for _ in range(2):
            with self.assertRaises(RuntimeError):
                breaker.call(fail)
        self.assertEqual(breaker.state, "open")
        with self.assertRaises(CircuitOpenError):
            breaker.call(lambda: "never runs")

    def test_half_open_trial_success_closes(self):
        now = [0.0]
        breaker = CircuitBreaker(failure_threshold=1, reset_timeout=10, clock=lambda: now[0])
        with self.assertRaises(RuntimeError):
            breaker.call(lambda: (_ for _ in ()).throw(RuntimeError()))
        now[0] = 11.0
        self.assertEqual(breaker.state, "half-open")
        self.assertEqual(breaker.call(lambda: "recovered"), "recovered")
        self.assertEqual(breaker.state, "closed")


class IdempotencyTests(unittest.TestCase):
    def test_duplicate_call_replays_without_reexecuting(self):
        store = IdempotencyStore()
        calls = {"n": 0}

        def send():
            calls["n"] += 1
            return {"message_id": "m1"}

        key = make_key("send_email", {"to": "a@example.com", "subject": "hi"})
        first, executed_first = store.get_or_run(key, send)
        second, executed_second = store.get_or_run(key, send)
        self.assertEqual(first, second)
        self.assertTrue(executed_first)
        self.assertFalse(executed_second)
        self.assertEqual(calls["n"], 1)

    def test_key_is_argument_order_independent(self):
        self.assertEqual(
            make_key("t", {"a": 1, "b": 2}),
            make_key("t", {"b": 2, "a": 1}),
        )


class AuditTests(unittest.TestCase):
    def test_append_and_read_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = AuditLog(Path(tmp) / "audit.jsonl")
            log.record(
                AuditRecord(
                    agent_id="agent-1",
                    tool="send_email",
                    arguments_hash=hash_arguments({"to": "a@example.com"}),
                    outcome="ok",
                    latency_ms=12.5,
                )
            )
            records = log.read_all()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].tool, "send_email")
            self.assertNotIn("a@example.com", Path(tmp, "audit.jsonl").read_text())


if __name__ == "__main__":
    unittest.main()
