"""Domain rules with no Django dependency: python -m unittest tests.test_pure"""
import unittest
from datetime import datetime, timedelta

from apps.analytics.scoring import csv_safe, popularity
from apps.events.states import can_transition, effective_status
from apps.orders.pricing import available, discount_amount
from apps.organizations.roles import role_can
from apps.payments.signature import sign, verify


class PureRules(unittest.TestCase):
    def test_discount_never_exceeds_subtotal(self):
        self.assertEqual(discount_amount(500_000, "percent", 20), 100_000)
        self.assertEqual(discount_amount(500_000, "fixed", 900_000), 500_000)
        self.assertEqual(discount_amount(500_000), 0)

    def test_availability_never_negative(self):
        self.assertEqual(available(10, 8, 1), 1)
        self.assertEqual(available(10, 9, 5), 0)

    def test_popularity_bounds_and_weights(self):
        self.assertEqual(popularity(10, 10, 50, 50, 100, 100, 0), 100)
        self.assertEqual(popularity(0, 0, 0, 0, 0, 0, 90), 0)
        self.assertEqual(popularity(10, 10, 0, 50, 0, 100, 30), 40)

    def test_status_transitions(self):
        self.assertTrue(can_transition("draft", "published"))
        self.assertFalse(can_transition("cancelled", "published"))
        start = datetime(2026, 1, 1, 10)
        end = start + timedelta(hours=2)
        self.assertEqual(effective_status("published", start, end, start), "ongoing")
        self.assertEqual(effective_status("published", start, end, end), "completed")
        self.assertEqual(effective_status("draft", start, end, end), "draft")

    def test_checkin_staff_has_no_finance(self):
        self.assertTrue(role_can("checkin", "checkin"))
        for capability in ("finance", "team", "attendees", "events", "tickets"):
            self.assertFalse(role_can("checkin", capability))

    def test_webhook_signature(self):
        self.assertTrue(verify("s", b"body", sign("s", b"body")))
        self.assertFalse(verify("s", b"tampered", sign("s", b"body")))
        self.assertFalse(verify("", b"body", sign("", b"body")))
        self.assertFalse(verify("s", b"body", "امضا"))

    def test_csv_formula_escape(self):
        self.assertEqual(csv_safe("=1+1"), "'=1+1")
        self.assertEqual(csv_safe("Ali"), "Ali")


if __name__ == "__main__":
    unittest.main()
