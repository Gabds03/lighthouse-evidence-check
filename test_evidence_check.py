import unittest

from evidence_check import numbers_ok


# Invented data for this test. It does not describe a company or a filing.
EVIDENCE = {
    "period": "Q4",
    "metrics": {"reported_change": "-0.37", "reported_count": "1,420"},
}


class EvidenceCheckTests(unittest.TestCase):
    def test_allows_saved_signed_and_grouped_numbers(self):
        self.assertTrue(numbers_ok("Q4 reported a change of −0.37 and a count of 1,420.", EVIDENCE))

    def test_rejects_changed_sign_or_rounded_value(self):
        for statement in ("The change was 0.37.", "The change was -0.4."):
            with self.subTest(statement=statement):
                self.assertFalse(numbers_ok(statement, EVIDENCE))

    def test_rejects_quarter_absent_from_evidence(self):
        self.assertFalse(numbers_ok("Q2 reported a change of -0.37.", EVIDENCE))

    def test_rejects_a_number_supplied_only_in_the_question(self):
        self.assertFalse(numbers_ok("The count was 2,000.", EVIDENCE, "Was the count 2,000?"))
