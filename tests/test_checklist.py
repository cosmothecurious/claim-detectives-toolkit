import unittest

from claim_detectives import Claim, Flag, Stamp, check_claim


def complete_claim(**overrides):
    """A claim with every checklist question answered."""
    base = dict(
        text="The new sign doubled foot traffic on our street.",
        numerator=200,
        denominator=1000,
        average=42.0,
        distribution="median 40, p90 61, one outlier shop at 300",
        silence_count=37,
        falsifier="Same-week counts on the control street rising equally.",
        ranking="busiest of 12 streets",
        ranking_gap="200 vs 190 visits",
        admission="all 12 streets in the district, counted the same way",
        evidence_for=True,
    )
    base.update(overrides)
    return Claim(**base)


class TestFlags(unittest.TestCase):
    def test_missing_denominator(self):
        report = check_claim(Claim(text="200 came back!", numerator=200))
        self.assertIn(Flag.MISSING_DENOMINATOR, report.flags)
        self.assertIsNone(report.rate)

    def test_denominator_present_gives_rate(self):
        report = check_claim(complete_claim())
        self.assertNotIn(Flag.MISSING_DENOMINATOR, report.flags)
        self.assertAlmostEqual(report.rate, 0.2)

    def test_average_without_distribution(self):
        report = check_claim(Claim(text="Average income rose.", average=5000))
        self.assertIn(Flag.AVERAGE_WITHOUT_DISTRIBUTION, report.flags)

    def test_average_with_distribution_is_clean(self):
        report = check_claim(complete_claim())
        self.assertNotIn(Flag.AVERAGE_WITHOUT_DISTRIBUTION, report.flags)

    def test_silence_uncounted_by_default(self):
        report = check_claim(Claim(text="Everyone loved it."))
        self.assertIn(Flag.SILENCE_UNCOUNTED, report.flags)

    def test_silence_counted(self):
        report = check_claim(complete_claim(silence_count=0))
        self.assertNotIn(Flag.SILENCE_UNCOUNTED, report.flags)

    def test_no_falsifier(self):
        report = check_claim(Claim(text="This method always works."))
        self.assertIn(Flag.NO_FALSIFIER, report.flags)

    def test_ranking_without_gap(self):
        report = check_claim(Claim(text="Ranked #1!", ranking="#1 of 40"))
        self.assertIn(Flag.RANKING_WITHOUT_GAP, report.flags)

    def test_ranking_with_gap_is_clean(self):
        report = check_claim(complete_claim())
        self.assertNotIn(Flag.RANKING_WITHOUT_GAP, report.flags)

    def test_guest_list_sample(self):
        report = check_claim(
            Claim(text="9,000 happy customers surveyed.", preselected=True)
        )
        self.assertIn(Flag.GUEST_LIST_SAMPLE, report.flags)

    def test_preselected_with_admission_note_is_clean(self):
        report = check_claim(
            complete_claim(
                preselected=True,
                admission="only loyalty members invited; stated openly",
            )
        )
        self.assertNotIn(Flag.GUEST_LIST_SAMPLE, report.flags)


class TestStamps(unittest.TestCase):
    def test_default_is_not_proven_yet(self):
        report = check_claim(Claim(text="Something happened."))
        self.assertEqual(report.stamp, Stamp.NOT_PROVEN_YET)

    def test_evidence_with_open_flags_never_overclaims(self):
        report = check_claim(
            Claim(text="200 came back!", numerator=200, evidence_for=True)
        )
        self.assertEqual(report.stamp, Stamp.NOT_PROVEN_YET)

    def test_clean_checklist_with_evidence_is_proven(self):
        report = check_claim(complete_claim())
        self.assertEqual(report.flags, [])
        self.assertEqual(report.stamp, Stamp.PROVEN)

    def test_contradiction_debunks(self):
        report = check_claim(
            complete_claim(evidence_for=False, evidence_against=True)
        )
        self.assertEqual(report.stamp, Stamp.DEBUNKED)

    def test_mundane_mechanism_explains(self):
        report = check_claim(
            complete_claim(
                evidence_for=False,
                explained_by="The counter was moved next to the bus stop.",
            )
        )
        self.assertEqual(report.stamp, Stamp.EXPLAINED)

    def test_conflicting_evidence_stays_unproven(self):
        report = check_claim(complete_claim(evidence_against=True))
        self.assertEqual(report.stamp, Stamp.NOT_PROVEN_YET)


class TestRender(unittest.TestCase):
    def test_render_mentions_flag_and_stamp(self):
        text = check_claim(Claim(text="200 came back!", numerator=200)).render()
        self.assertIn("MISSING_DENOMINATOR", text)
        self.assertIn("NOT PROVEN YET", text)


if __name__ == "__main__":
    unittest.main()
