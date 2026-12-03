import unittest

from jobscraping.processing.language_requirements import (
    extract_language_requirements,
    guess_required_languages,
)
from jobscraping.profiles.dani import assess_language


class LanguageEvidenceTests(unittest.TestCase):
    def test_named_levels_do_not_leak_between_languages(self):
        evidence = extract_language_requirements("Deutsch C1 Englisch B1 erforderlich")
        self.assertEqual(
            [(e.language, e.status, e.levels) for e in evidence],
            [("de", "required", ("C1",)), ("en", "required", ("B1",))],
        )

    def test_dani_policy_examples(self):
        cases = [
            ("Native German required", 0, True),
            ("Native German is desirable", 1, False),
            ("Fluent in German and English required", -4, False),
            ("Deutsch C1 Englisch B1 erforderlich", -4, False),
            ("Erforderliche Sprachen Deutsch C2 Englisch B2", -4, False),
            ("Fließende Deutsch- und sehr gute Englischkenntnisse", -4, False),
            ("Sehr gute Deutsch- und Englischkenntnisse", -2.5, False),
            ("Fließende Deutschkenntnisse; weitere Fremdsprachen von Vorteil", -4, False),
            ("English C1; German or Chinese is a plus, not a requirement", 2, False),
            ("Fluent English required", 2, False),
            ("English or German fluently", 1, False),
            ("Attach documents in German or English", 1, False),
            ("Good German, B2 sufficient", -3, False),
            ("German B1 sufficient", -.75, False),
            ("German B1, C1 required", -4, False),
            ("German required", -1.5, False),
            ("German knowledge required", -1.5, False),
            ("Excellent German required", -2.5, False),
            ("Negotiation-level German", -4, False),
            ("No German required", 1, False),
            ("German not required", 1, False),
            ("German", 1, False),
            ("Our German company works internationally", 1, False),
            ("Native German required; no German required", 0, True),
            ("Fluent German required; German is a plus", -4, False),
            ("English C2 required; good German required", -1.5, False),
            ("Fluent German, other languages optional", -4, False),
            ("Fluent German and English is a plus", -4, False),
            ("Fluent English required and German optional", 2, False),
            ("Deutsch auf muttersprachlichem Niveau erforderlich", 0, True),
            ("Deutsch als Muttersprache erwünscht", 1, False),
            ("Keine Deutschkenntnisse erforderlich", 1, False),
            ("German knowledge is necessary", -1.5, False),
            ("Deutsch und Englisch verhandlungssicher", -4, False),
            ("Deutsch und Englisch B2 erforderlich", -3, False),
            ("German and fluent English", 2, False),
            ("Our cloud-native products require fluent German", -4, False),
            ("German required for cloud-native projects", -1.5, False),
            ("German is not required, native English required", 2, False),
            ("Fluent German required but other languages optional", -4, False),
            ("German or English required and native German is mandatory", 0, True),
        ]
        for text, adjustment, excluded in cases:
            with self.subTest(text=text):
                evidence = extract_language_requirements(text)
                result = assess_language(evidence, posting_language="en")
                self.assertEqual(result["language_adjustment"], adjustment)
                self.assertEqual(result["language_excluded"], excluded)
                self.assertTrue(result["language_reason"])

    def test_posting_language_rewards_and_penalties(self):
        self.assertEqual(
            assess_language(extract_language_requirements("International team"), "en")["language_adjustment"],
            1,
        )
        self.assertEqual(
            assess_language(extract_language_requirements("English B2 required"), "en")["language_adjustment"],
            2,
        )
        self.assertEqual(
            assess_language(extract_language_requirements("Internationales Team"), "de")["language_adjustment"],
            -3,
        )
        self.assertEqual(
            assess_language(extract_language_requirements("English B2 required"), "de")["language_adjustment"],
            0,
        )
        for language in (None, "mixed"):
            self.assertEqual(
                assess_language(
                    extract_language_requirements("International team"), language
                )["language_adjustment"],
                0,
            )

    def test_distinct_and_shared_modifiers_are_evidence(self):
        distinct = extract_language_requirements("Fließende Deutsch- und sehr gute Englischkenntnisse")
        self.assertEqual([e.proficiency for e in distinct], ["fluent", "very_good"])
        shared = extract_language_requirements("Sehr gute Deutsch- und Englischkenntnisse")
        self.assertEqual([e.proficiency for e in shared], ["very_good", "very_good"])

    def test_guessed_required_languages_are_ordered_and_condensed(self):
        self.assertEqual(
            guess_required_languages(
                "English B2 required; Deutsch C1 erforderlich; French is a plus"
            ),
            {"German": "C1", "English": "B2"},
        )
        self.assertEqual(
            guess_required_languages("Fluent English required; German is optional"),
            {"English": "fluent"},
        )
