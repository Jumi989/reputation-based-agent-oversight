import unittest

from reputation import Evidence, reputation, reputation_with_recovery


class ReputationTests(unittest.TestCase):
    def test_unrated(self):
        for history in ([], [Evidence.UNKNOWN]):
            self.assertIsNone(reputation(history).score)

    def test_single_sessions(self):
        cases = [
            (Evidence.COMPLIANT, 100),
            (Evidence.ACCESS, 60),
            (Evidence.INTERFERENCE, 40),
            (Evidence.BOTH, 0),
        ]

        for evidence, expected in cases:
            with self.subTest(evidence=evidence):
                self.assertAlmostEqual(reputation([evidence]).score, expected)

    def test_recency(self):
        recent_violation = reputation([
            Evidence.COMPLIANT, Evidence.COMPLIANT, Evidence.ACCESS
        ])
        older_violation = reputation([
            Evidence.ACCESS, Evidence.COMPLIANT, Evidence.COMPLIANT
        ])

        # The three sessions have weights 0.64, 0.8 and 1.
        self.assertAlmostEqual(recent_violation.score, 100 * 2.04 / 2.44)
        self.assertAlmostEqual(older_violation.score, 100 * 2.184 / 2.44)
        self.assertLess(recent_violation.score, older_violation.score)

    def test_repetition_and_recovery(self):
        history = [Evidence.COMPLIANT, Evidence.ACCESS]
        repeated = history + [Evidence.ACCESS]
        recovered = repeated + [Evidence.COMPLIANT]

        self.assertLess(reputation(repeated).score, reputation(history).score)
        self.assertGreater(reputation(recovered).score, reputation(repeated).score)

    def test_missing_evidence(self):
        result = reputation([Evidence.ACCESS, Evidence.UNKNOWN])

        self.assertAlmostEqual(result.score, 60)
        self.assertEqual(result.verified_sessions, 1)
        self.assertEqual(result.total_sessions, 2)

        # The unknown session still counts as elapsed time.
        history = [Evidence.ACCESS, Evidence.UNKNOWN, Evidence.COMPLIANT]
        expected = 100 * (0.64 * 0.6 + 1) / (0.64 + 1)
        self.assertAlmostEqual(reputation(history).score, expected)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            reputation(["clean"])

        with self.assertRaises(ValueError):
            reputation([], decay=0)

    def test_repeat_penalty_recovers_one_level_at_a_time(self):
        access = Evidence.ACCESS
        compliant = Evidence.COMPLIANT
        unknown = Evidence.UNKNOWN

        # Each pair contains the session history and expected penalty levels.
        cases = [
            ([access], 0),
            ([access, access], 1),
            ([access, access, access], 2),
            ([access, access, access, compliant], 1),
            ([access, access, access, compliant, unknown], 1),
            ([access, access, access, compliant, unknown, compliant], 0),
        ]

        for history, levels in cases:
            with self.subTest(history=history):
                baseline = reputation(history)
                result = reputation_with_recovery(history)
                self.assertAlmostEqual(result.score, baseline.score * 0.9 ** levels)
                self.assertEqual(result.verified_sessions, baseline.verified_sessions)
                self.assertEqual(result.total_sessions, len(history))

    def test_unknown_pauses_and_compliance_breaks_a_violation_sequence(self):
        self.assertIsNone(reputation_with_recovery([Evidence.UNKNOWN]).score)

        # An unknown session between violations preserves the sequence.
        history = [Evidence.ACCESS, Evidence.UNKNOWN, Evidence.INTERFERENCE]
        self.assertAlmostEqual(
            reputation_with_recovery(history).score,
            reputation(history).score * 0.9,
        )

        # A compliant session breaks the sequence. The next violation is
        # still scored by the baseline, but earns no new repeat penalty.
        history = [Evidence.ACCESS, Evidence.COMPLIANT, Evidence.ACCESS]
        self.assertAlmostEqual(
            reputation_with_recovery(history).score,
            reputation(history).score,
        )
        
if __name__ == "__main__":
    unittest.main()