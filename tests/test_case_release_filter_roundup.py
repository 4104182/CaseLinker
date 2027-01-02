"""Regression tests for multi-match roundup detection and leading footer stripping."""

import unittest

from collector.case_release_filter import classify_release, lead_text


class CaseReleaseFilterRoundupTests(unittest.TestCase):
    def test_later_multi_person_match_triggers_roundup(self):
        title = "Child sexual exploitation update"
        body = (
            "After 2 men were interviewed last week, police arrested 5 suspects "
            "for possession of child abuse material."
        )
        self.assertEqual(classify_release(title, body), "roundup")

    def test_later_arrest_count_triggers_roundup(self):
        title = "Child sexual exploitation update"
        body = (
            "Following 1 arrest in May, investigators made 4 arrests this week "
            "in a child exploitation probe."
        )
        self.assertEqual(classify_release(title, body), "roundup")

    def test_small_counts_only_remain_keep(self):
        title = "Child sexual exploitation case"
        body = (
            "2 men were interviewed and 1 arrest was made for possession of "
            "child abuse material."
        )
        self.assertEqual(classify_release(title, body), "keep")

    def test_footer_at_start_of_body_is_stripped(self):
        body = (
            "About the ICAC\n"
            "The Internet Crimes Against Children task force investigates child exploitation."
        )
        self.assertEqual(lead_text(body), "")
        self.assertEqual(classify_release("Man charged after a burglary", body), "skip")

    def test_footer_after_body_preserves_lead(self):
        body = (
            "He was charged with burglary.\n\n"
            "About the ICAC\n"
            "The Internet Crimes Against Children task force investigates child exploitation."
        )
        self.assertEqual(lead_text(body), "He was charged with burglary.")
        self.assertEqual(classify_release("Man charged after a burglary", body), "skip")


if __name__ == "__main__":
    unittest.main()
