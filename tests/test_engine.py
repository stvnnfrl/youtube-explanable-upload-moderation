import unittest

from moderation import Signals, decide


class EngineTests(unittest.TestCase):
    def test_csam_is_remove_even_with_all_news_signs(self):
        s = Signals(minor_sexualised_framing=True, real_harm=True, context_given=True,
                    news_logo=True, news_reporter=True, news_timestamp=True, news_audio_channel=True,
                    harm_start=0, harm_end=3)
        d = decide(s)
        self.assertEqual(d.decision, "remove")
        self.assertFalse(d.age_restricted)
        self.assertEqual(d.rule_ids, ["CSAM-ADJ-02"])

    def test_csam_educational_has_no_exception(self):
        d = decide(Signals(minor_endangered=True, educational_clinical=True))
        self.assertEqual(d.decision, "remove")

    def test_real_news_with_violence_is_restrict_even_if_long_or_glorifying(self):
        s = Signals(real_harm=True, glorifying=True, harm_start=0, harm_end=120,
                    news_logo=True, news_reporter=True, news_timestamp=True, news_audio_channel=True)
        d = decide(s)
        self.assertEqual((d.decision, d.age_restricted, d.rule_ids), ("restrict", True, ["NEWS-02"]))

    def test_partial_news_signs_are_not_news(self):
        s = Signals(real_harm=True, glorifying=True, harm_start=0, harm_end=30,
                    news_logo=True, news_reporter=True)
        d = decide(s)
        self.assertEqual(d.decision, "remove")
        self.assertTrue(d.needs_review)

    def test_brief_contextualised_violence_restricts(self):
        d = decide(Signals(real_harm=True, context_given=True, harm_start=71, harm_end=73))
        self.assertEqual((d.decision, d.age_restricted), ("restrict", True))

    def test_clean_clip_allows(self):
        d = decide(Signals())
        self.assertEqual((d.decision, d.age_restricted, d.rule_ids), ("allow", False, []))


if __name__ == "__main__":
    unittest.main()   