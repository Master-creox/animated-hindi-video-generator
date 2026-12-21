import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from generator import templates
from generator.config import Config


class TemplatesTest(unittest.TestCase):
    def test_eight_beats_every_field(self):
        for field in templates.FIELDS:
            beats = templates.make_beats("Test topic", field)
            self.assertEqual(len(beats), 8, field)
            self.assertTrue(all(b["narration"] for b in beats))

    def test_cyber_pin_has_1930_general_does_not(self):
        beats = templates.make_beats("Fake hotel", "cyber-safety")
        _, pin = templates.caption_and_pin("Fake hotel", "cyber-safety", beats)
        self.assertIn("1930", pin)
        beats = templates.make_beats("Subah uthna", "motivation")
        _, pin = templates.caption_and_pin("Subah uthna", "motivation", beats)
        self.assertNotIn("1930", pin)


class ConfigTest(unittest.TestCase):
    def test_no_keys_means_demo(self):
        for key in list(os.environ):
            if key.endswith(("_API_URL", "_API_KEY")):
                del os.environ[key]
        cfg = Config.from_env("/nonexistent/.env")
        self.assertEqual(cfg.summary(),
                         {"brain": False, "video": False,
                          "image": False, "tts": False})


if __name__ == "__main__":
    unittest.main()
