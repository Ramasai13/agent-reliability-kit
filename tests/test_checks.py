import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_reliability.checks import (
    check_budget,
    check_field_types,
    check_max_steps,
    check_required_fields,
    check_tool_permissions,
    run_checks,
)


class RequiredFieldsTests(unittest.TestCase):
    def test_all_present_passes(self):
        self.assertTrue(
            check_required_fields({"to": "a@example.com", "subject": "hi"},
                                  ["to", "subject"]).passed
        )

    def test_missing_none_and_empty_fail_together(self):
        result = check_required_fields({"to": "", "subject": None},
                                       ["to", "subject", "body"])
        self.assertFalse(result.passed)
        for name in ("to", "subject", "body"):
            self.assertIn(name, result.detail)


class FieldTypeTests(unittest.TestCase):
    def test_bool_is_not_an_int(self):
        self.assertFalse(check_field_types({"count": True}, {"count": int}).passed)
        self.assertTrue(check_field_types({"count": 3}, {"count": int}).passed)

    def test_absent_fields_are_skipped(self):
        self.assertTrue(check_field_types({}, {"count": int}).passed)


class PermissionTests(unittest.TestCase):
    def test_disallowed_tool_fails_and_is_named(self):
        result = check_tool_permissions(
            ["search", "send_email", "delete_record"], ["search", "send_email"]
        )
        self.assertFalse(result.passed)
        self.assertIn("delete_record", result.detail)

    def test_allowlisted_calls_pass(self):
        self.assertTrue(
            check_tool_permissions(["search", "search"], ["search"]).passed
        )


class BudgetAndStepTests(unittest.TestCase):
    def test_spending_exactly_the_budget_passes(self):
        self.assertTrue(check_budget(1.00, 1.00).passed)
        self.assertFalse(check_budget(1.01, 1.00).passed)

    def test_negative_budget_is_a_programming_error(self):
        with self.assertRaises(ValueError):
            check_budget(0, -1)

    def test_step_cap(self):
        self.assertTrue(check_max_steps(10, 10).passed)
        self.assertFalse(check_max_steps(11, 10).passed)


class ReportTests(unittest.TestCase):
    def test_report_collects_all_failures(self):
        report = run_checks(
            check_required_fields({}, ["to"]),
            check_budget(2, 1),
            check_max_steps(3, 10),
        )
        self.assertFalse(report.passed)
        self.assertEqual(len(report.failures), 2)
        self.assertIn("2 of 3", report.summary())

    def test_all_passing_report(self):
        report = run_checks(check_budget(0.5, 1), check_max_steps(1, 10))
        self.assertTrue(report.passed)
        self.assertEqual(report.summary(), "2/2 checks passed")


if __name__ == "__main__":
    unittest.main()
