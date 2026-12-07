"""Regression tests for core gameplay and persistence behavior."""
import unittest

from combat.status_effects import StatusContainer
from systems.save_manager import SaveManager, default_save


class StatusEffectRegressionTests(unittest.TestCase):
    def test_damage_does_not_continue_after_effect_expires(self):
        effects = StatusContainer()
        effects.apply("poison", 0.25, 4.0)

        damage = effects.update(0.5)

        self.assertEqual(damage, [("poison", 1.0)])
        self.assertFalse(effects.has("poison"))

    def test_negative_delta_time_does_not_create_damage(self):
        effects = StatusContainer()
        effects.apply("burn", 1.0, 5.0)

        self.assertEqual(effects.update(-0.5), [])
        self.assertTrue(effects.has("burn"))


class SaveDataRegressionTests(unittest.TestCase):
    def test_nested_save_defaults_are_preserved(self):
        loaded = {"settings": {"music_volume": 0.2}, "stats": {"deaths": 3}}

        merged = SaveManager._merge_defaults(default_save(), loaded)

        self.assertEqual(merged["settings"]["music_volume"], 0.2)
        self.assertEqual(merged["settings"]["sfx_volume"], 0.5)
        self.assertEqual(merged["stats"]["deaths"], 3)
        self.assertIn("damage_taken", merged["stats"])

    def test_recording_already_discovered_boss_does_not_increment_count(self):
        manager = SaveManager.__new__(SaveManager)
        manager.data = default_save()
        manager.data["bosses_discovered"] = ["abyss_guardian"]
        manager.data["bosses_defeated"] = 1

        manager.record_run({
            "victory": True,
            "boss": "abyss_guardian",
            "time": 120.0,
            "gold": 10,
            "kills": 5,
            "weapons": [],
            "relics": [],
        })

        self.assertEqual(manager.data["bosses_defeated"], 1)
        self.assertEqual(manager.data["bosses_discovered"], ["abyss_guardian"])
        self.assertNotIn(True, manager.data["bosses_discovered"])


if __name__ == "__main__":
    unittest.main()
