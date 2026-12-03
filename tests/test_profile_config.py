import unittest
from dataclasses import FrozenInstanceError, fields

from jobscraping.config.models import ProfileConfig
from jobscraping.profiles.dani import DANI_PROFILE


class ProfileConfigTests(unittest.TestCase):
    def test_profile_config_is_frozen_and_has_decided_defaults(self):
        config = ProfileConfig(name="sample")

        self.assertEqual(config.threshold, 0.01)
        self.assertEqual(config.salary_bearable, 4100)
        self.assertEqual(config.locations_primary, ())
        self.assertEqual(config.locations_secondary, ())
        self.assertEqual(config.scoring, {})
        self.assertEqual(config.language, {})
        self.assertEqual(config.outputs, {})
        with self.assertRaises(FrozenInstanceError):
            config.__setattr__("threshold", 0.5)
        self.assertNotIn("path", {field.name for field in fields(config)})

    def test_dani_profile_config_assembles_profile_defaults(self):
        self.assertEqual(DANI_PROFILE.name, "dani")
        self.assertEqual(DANI_PROFILE.threshold, 0.01)
        self.assertEqual(DANI_PROFILE.salary_bearable, 2600)
        self.assertEqual(
            DANI_PROFILE.locations_primary,
            ("vienna", "wien", "österreich", "austria", "remote"),
        )
        self.assertEqual(
            DANI_PROFILE.locations_secondary,
            (
                "st. pölten",
                "sankt pölten",
                "wiener neudorf",
                "linz",
                "krems",
                "nussdorf",
                "klosterneuburg",
                "schwechat",
                "brunn am gebirge",
                "graz",
            ),
        )
        self.assertIn("roles_priority_commercial_finance", DANI_PROFILE.scoring)
        self.assertEqual(DANI_PROFILE.language["fluent"], -4.0)
        self.assertEqual(
            DANI_PROFILE.outputs["company_locations"], ("vienna", "wien")
        )


if __name__ == "__main__":
    unittest.main()
