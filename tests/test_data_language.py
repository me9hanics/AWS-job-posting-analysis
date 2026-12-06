import unittest

from jobscraping.data.language import analyze_postings_language


class AnalyzePostingsLanguageTests(unittest.TestCase):
    def test_only_missing_preserves_supplied_annotations(self):
        postings = {
            "empty": {"language": ""},
            "german": {"language": "de"},
            "missing": {"description": "We work in a German office."},
        }

        analyze_postings_language(postings, only_missing=True)

        self.assertEqual(postings["empty"]["language"], "")
        self.assertEqual(postings["german"]["language"], "de")
        self.assertIn("language", postings["missing"])

    def test_default_still_replaces_an_existing_annotation(self):
        postings = {"record": {"language": "de", "description": ""}}

        analyze_postings_language(postings)

        self.assertIsNone(postings["record"]["language"])


if __name__ == "__main__":
    unittest.main()
