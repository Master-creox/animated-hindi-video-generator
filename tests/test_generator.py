import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from generator import pixabay, templates, voices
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
                          "image": False, "tts": False, "pixabay": False})



class PixabayTest(unittest.TestCase):
    HITS = [
        {"id": 1, "type": "film", "pageURL": "https://pixabay.com/videos/1/",
         "user": "a", "tags": "city",
         "videos": {"medium": {"url": "https://cdn.example/1.mp4",
                               "width": 1920, "height": 1080}}},
        {"id": 2, "type": "animation",
         "pageURL": "https://pixabay.com/videos/2/", "user": "b",
         "tags": "2d character",
         "videos": {"medium": {"url": "https://cdn.example/2.mp4",
                               "width": 720, "height": 1280}}},
    ]

    def test_pick_prefers_vertical_animation(self):
        self.assertEqual(pixabay.pick_video(self.HITS)["id"], 2)

    def test_local_assets_scan(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "char.mp4").write_bytes(b"x")
            Path(tmp, "notes.txt").write_text("x")
            self.assertEqual([p.name for p in pixabay.local_assets(tmp)],
                             ["char.mp4"])


class VoicesTest(unittest.TestCase):
    def test_parse_dialogue_script(self):
        beats = voices.parse_script(
            "[Ruko!] HOST: Ruko, socho.\nVILLAIN: OTP batao!\n"
            "GUEST: Arre!\nBina tag wali line.")
        self.assertEqual([b["speaker"] for b in beats],
                         ["host", "villain", "guest", "host"])
        self.assertEqual(beats[0]["overlay"], "Ruko!")

    def test_each_speaker_distinct_voice(self):
        host = voices.EDGE_VOICES["host"]
        guest = voices.EDGE_VOICES["guest"]
        villain = voices.EDGE_VOICES["villain"]
        self.assertNotEqual(host[0], guest[0])       # male vs female
        self.assertNotEqual(host[2], villain[2])     # villain deeper pitch

    def test_roleplay_template_speakers(self):
        beats = templates.roleplay_beats()
        self.assertEqual(len(beats), 8)
        self.assertEqual({b["speaker"] for b in beats},
                         {"host", "guest", "villain"})


if __name__ == "__main__":
    unittest.main()
