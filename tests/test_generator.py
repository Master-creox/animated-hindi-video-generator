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
            if key.endswith(("_API_URL", "_API_KEY", "_TOKEN", "_KEY",
                             "_PROVIDER")):
                del os.environ[key]
        cfg = Config.from_env("/nonexistent/.env")
        self.assertEqual(cfg.summary(),
                         {"brain": False, "video": False,
                          "image": False, "tts": False, "pixabay": False,
                          "agnes_video": False, "fal_video": False,
                          "replicate_video": False,
                          "huggingface_image": False,
                          "pollinations_image": False})
        # auto with no keys = no AI provider (pollinations is opt-in)
        self.assertEqual(cfg.resolved_image_provider(), "")
        self.assertEqual(cfg.resolved_video_provider(), "")
        self.assertEqual(cfg.resolved_image_provider("pollinations"),
                         "pollinations")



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


class CastTest(unittest.TestCase):
    def test_cast_names(self):
        from generator import scenes
        self.assertEqual(
            scenes.CAST_NAMES,
            ["host1", "host2", "guest", "villain", "fb-host1", "fb-host2"])

    def test_roleplay_shows_speaker(self):
        from generator import scenes
        self.assertEqual(scenes.resolve_cast({"speaker": "villain"},
                                             "fb-host2"), "villain")
        self.assertEqual(scenes.resolve_cast({"speaker": "guest"},
                                             "fb-host1"), "guest")
        self.assertEqual(scenes.resolve_cast({"speaker": "host"},
                                             "fb-host2"), "fb-host2")
        self.assertEqual(scenes.resolve_cast({}, "host2"), "host2")
        self.assertEqual(scenes.resolve_cast({}, "bogus"), "host1")

    def test_fb_asset_pack_bundled(self):
        from generator import scenes
        for cast in ("fb-host1", "fb-host2"):
            for pose in ("wave", "point", "thumbs", "both_up"):
                self.assertIsNotNone(scenes._asset_image(cast, pose),
                                     f"{cast} {pose}")

    def test_each_cast_renders_differently(self):
        import hashlib
        from generator import scenes
        beat = templates.make_beats("Subah jaldi uthna", "motivation")[0]
        hashes = set()
        for cast in scenes.CAST_NAMES:
            img = scenes.render_frame(beat, "Subah jaldi uthna", 0.5, 0, 8,
                                      seed=13, cast=cast)
            self.assertEqual(img.size, (1080, 1920))
            hashes.add(hashlib.md5(img.tobytes()).hexdigest())
        self.assertEqual(len(hashes), len(scenes.CAST_NAMES))


class TalkingBodyTest(unittest.TestCase):
    def test_rhythmic_mouth_opens_and_closes(self):
        from generator import scenes
        levels = [scenes.rhythmic_mouth(i / 20) for i in range(100)]
        self.assertGreater(max(levels), 0.7)      # wide open
        self.assertIn(0.0, levels)                 # closed in pauses

    def test_pose_switching_inside_beat(self):
        from generator import scenes
        poses = {scenes._pose_at("wave", i / 10) for i in range(50)}
        self.assertTrue({"wave", "point", "thumbs"} <= poses)
        self.assertEqual(scenes._pose_at("walk", 2.0), "walk")

    def test_body_motion_moves_and_enters(self):
        from generator import scenes
        dx0, dy0, tilt0, _, _ = scenes._body_motion(0.0)
        dx1, dy1, tilt1, sx, sy = scenes._body_motion(1.3)
        self.assertLess(dx0, -300)                 # walk-in from left
        self.assertGreater(dx1, -40)               # settled in place
        self.assertNotEqual(round(dy0), round(dy1))  # bounce
        self.assertNotEqual(round(tilt0, 2), round(tilt1, 2))
        self.assertAlmostEqual(sx * sy, 1.0, places=2)  # squash-stretch

    def test_mouth_open_vs_closed_frame_differs(self):
        import hashlib
        from generator import scenes
        beat = templates.make_beats("Subah jaldi uthna", "motivation")[2]
        hashes = set()
        for cast in ("fb-host2", "guest", "villain"):
            for mouth in (0.0, 1.0):
                img = scenes.render_frame(beat, "Subah jaldi uthna", 0.5,
                                          2, 8, seed=13, cast=cast,
                                          mouth=mouth, seconds=5.0)
                hashes.add(hashlib.md5(img.tobytes()).hexdigest())
        self.assertEqual(len(hashes), 6)           # every mouth differs

    def test_body_position_changes_across_frames(self):
        import hashlib
        from generator import scenes
        beat = templates.make_beats("Subah jaldi uthna", "motivation")[2]
        hashes = set()
        for t in (0.05, 0.3, 0.55, 0.8):
            img = scenes.render_frame(beat, "Subah jaldi uthna", t, 2, 8,
                                      seed=13, cast="fb-host2",
                                      mouth=0.5, seconds=5.0)
            hashes.add(hashlib.md5(img.tobytes()).hexdigest())
        self.assertEqual(len(hashes), 4)

    def test_mouth_levels_from_voice_amplitude(self):
        import subprocess
        import tempfile
        from generator import pipeline
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp) / "voice.wav"
            # 1s loud tone, 1s silence, 1s loud tone
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error",
                 "-f", "lavfi", "-i", "sine=frequency=220:duration=1",
                 "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=1",
                 "-f", "lavfi", "-i", "sine=frequency=330:duration=1",
                 "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1",
                 str(audio)], check=True)
            levels = pipeline.mouth_levels_for_audio(audio, 3.0)
            self.assertEqual(len(levels), 60)
            self.assertGreater(max(levels[:18]), 0.7)   # speaking
            self.assertEqual(max(levels[24:36]), 0.0)    # pause: shut
            self.assertGreater(max(levels[44:]), 0.7)    # speaking again


class AiProvidersTest(unittest.TestCase):
    def test_provider_resolution_priority(self):
        cfg = Config(agnes_key="k", fal_key="k", hf_token="k")
        self.assertEqual(cfg.resolved_video_provider(), "agnes")
        self.assertEqual(cfg.resolved_video_provider("fal"), "fal")
        self.assertEqual(cfg.resolved_video_provider("none"), "")
        self.assertEqual(cfg.resolved_image_provider(), "huggingface")
        cfg2 = Config(image_provider="pollinations")
        self.assertEqual(cfg2.resolved_image_provider(), "pollinations")
        self.assertTrue(cfg2.has_image)

    def test_scene_prompt_has_character_lock(self):
        from generator import pipeline
        beat = {"overlay": "Ruko!", "narration": "Pehle socho."}
        prompt = pipeline.scene_prompt("fb-host1", beat, "Fake call")
        self.assertIn("black-rimmed glasses", prompt)
        self.assertIn("clean-shaven", prompt)
        self.assertIn("no text", prompt)
        prompt2 = pipeline.scene_prompt("fb-host2", beat, "Fake call")
        self.assertIn("curly black hair", prompt2)
        self.assertNotIn("glasses, plain", prompt2)

    def test_pollinations_url_and_retry(self):
        import tempfile
        from unittest import mock
        from generator import providers
        cfg = Config()
        calls = []

        def fake_get(url, key, timeout):
            calls.append(url)
            if len(calls) == 1:
                raise providers.ProviderError(
                    "GET x -> HTTP 402: free limit (Retry-After: 1)")
            return b"\xff\xd8\xff" + b"x" * 3000, "image/jpeg", {}

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(providers, "_get", fake_get), \
                mock.patch.object(providers.time, "sleep",
                                  lambda s: None):
            dest = Path(tmp) / "scene.jpg"
            providers.pollinations_image(cfg, "host waving", dest,
                                         seed=7)
            self.assertTrue(dest.exists())
        self.assertEqual(len(calls), 2)          # waited + retried
        self.assertIn("image.pollinations.ai/prompt/", calls[0])
        self.assertIn("seed=7", calls[0])
        self.assertIn("width=576", calls[0])

    def test_huggingface_needs_token(self):
        from generator import providers
        with self.assertRaises(providers.ProviderError):
            providers.huggingface_image(Config(), "x", Path("/tmp/x.jpg"))

    def test_agnes_job_flow_mocked(self):
        import json as _json
        import tempfile
        from unittest import mock
        from generator import providers
        cfg = Config(agnes_key="test-key")
        seen = {}

        def fake_request(url, key, payload, timeout):
            seen["url"], seen["payload"] = url, payload
            return _json.dumps({"video_id": "v123"}).encode(), \
                "application/json"

        def fake_get(url, key, timeout):
            seen["poll"] = url
            return _json.dumps(
                {"status": "completed",
                 "url": "https://cdn.example/clip.mp4"}).encode(), \
                "application/json", {}

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(providers, "_request", fake_request), \
                mock.patch.object(providers, "_get", fake_get), \
                mock.patch.object(providers, "_download",
                                  lambda u, t: b"fake-mp4"):
            dest = Path(tmp) / "clip.mp4"
            providers.agnes_video(cfg, "host waving", 5, dest)
            self.assertEqual(dest.read_bytes(), b"fake-mp4")
        self.assertTrue(seen["url"].endswith("/v1/videos"))
        self.assertEqual(seen["payload"]["model"],
                         "agnes-video-2.5-flash")
        self.assertEqual(seen["payload"]["size"], "720P")
        self.assertEqual(seen["payload"]["seconds"], "5")
        self.assertIn("video_id=v123", seen["poll"])

    def test_overlay_baked_on_ai_image(self):
        import tempfile
        from PIL import Image
        from generator import pipeline
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "ai.jpg"
            Image.new("RGB", (576, 1024), (30, 90, 160)).save(src)
            out = Path(tmp) / "framed.jpg"
            pipeline._overlay_on_image(src, "Dhyaan Do!", out)
            img = Image.open(out)
            self.assertEqual(img.size, (1080, 1920))
