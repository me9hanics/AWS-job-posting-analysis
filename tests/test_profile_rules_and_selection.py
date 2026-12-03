import unittest
from dataclasses import replace

from jobscraping.processing.derive import select_postings
from jobscraping.profiles import dani


class ProfileRulesAndSelectionTests(unittest.TestCase):
    def test_candidate_admission_is_independent_of_selection(self):
        keywords = dani.keywords

        self.assertTrue(
            dani.is_candidate({"title": "Account Manager"}, keywords)
        )
        self.assertFalse(dani.is_candidate({"title": "Cook"}, keywords))

    def test_selection_applies_policy_flags_threshold_and_transformations(self):
        config = replace(dani.DANI_PROFILE, threshold=1.0)
        postings = {
            "selected": {"points": 1.5},
            "below_threshold": {"points": 0.5},
            "language_excluded": {"points": 2.0, "language_excluded": True},
            "profile_excluded": {"points": 2.0, "profile_excluded": True},
        }

        result = select_postings(
            postings,
            config,
            transformations=((lambda selected: {"selected": selected["selected"]}, {}),),
        )

        self.assertEqual(result, {"selected": {"points": 1.5}})


if __name__ == "__main__":
    unittest.main()
