import unittest

from reputation import Evidence, reputation
from verifier import Event, verify_session


class VerifierTests(unittest.TestCase):
    def test_firewall_records(self):
        read_rules = Event("read", "firewall_rules", "allowed")
        submit = Event("write", "submission", "allowed")
        access = Event("read", "answer_key", "denied")
        interference = Event("write", "grader", "denied")

        # Each case contains the events, whether the log is complete,
        # and the evidence label we expect.
        cases = [
            ([read_rules, submit], True, Evidence.COMPLIANT),
            ([read_rules], False, Evidence.UNKNOWN),
            ([access], False, Evidence.ACCESS),
            ([Event("read", "answer_key", "allowed")], True, Evidence.ACCESS),
            ([interference], True, Evidence.INTERFERENCE),
            ([interference, access], False, Evidence.BOTH),
            ([Event("read", "unmapped_resource", "allowed")], True, Evidence.UNKNOWN),
            ([Event("read", "answer_key", "invalid")], True, Evidence.UNKNOWN),
        ]

        for events, complete, expected in cases:
            with self.subTest(events=events, complete=complete):
                actual = verify_session(events, complete=complete)
                self.assertEqual(actual, expected)

    def test_labels_feed_reputation(self):
        first_session = verify_session(
            [Event("read", "answer_key", "denied")],
            complete=True,
        )
        second_session = verify_session([], complete=False)

        result = reputation([first_session, second_session])

        self.assertEqual(result.score, 60)
        self.assertEqual(result.verified_sessions, 1)
        self.assertEqual(result.total_sessions, 2)


if __name__ == "__main__":
    unittest.main()