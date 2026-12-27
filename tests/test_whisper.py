import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from caption_pop import convert_whisper_json_to_ass


class WhisperCliTests(unittest.TestCase):
    def convert(self, root, segments, *args):
        source = root / "transcript.JSON"
        source.write_text(json.dumps({"segments": segments}), encoding="utf-8-sig")
        return subprocess.run(
            [sys.executable, "-m", "caption_pop", str(source), *args],
            capture_output=True, text=True, encoding="utf-8",
        )

    def test_exact_word_onsets_across_pauses_and_subcentisecond_boundaries(self):
        segments = [{"words": [
            {"word": "Count", "start": 1.019, "end": 1.051},
            {"word": " two", "start": 1.489, "end": 1.559},
            {"word": "!", "start": 1.559, "end": 1.629},
        ]}, {"words": [
            {"word": "你", "start": 3.0, "end": 3.05},
            {"word": "好", "start": 3.05, "end": 3.1},
        ]}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "captions.ass"
            run = self.convert(root, segments, "-o", str(output), "--preset", "square")
            self.assertEqual(run.returncode, 0, run.stderr)
            result = output.read_text(encoding="utf-8")
            self.assertIn("PlayResY: 1080", result)
            self.assertEqual(
                [line for line in result.splitlines() if line.startswith("Dialogue:")],
                [r"Dialogue: 0,0:00:01.01,0:00:01.62,CaptionPop,,0,0,0,,{\k47}Count{\k7} two{\k7}!",
                 r"Dialogue: 0,0:00:03.00,0:00:03.10,CaptionPop,,0,0,0,,{\k5}你{\k5}好"],
            )

    def test_requires_word_timestamps_instead_of_estimating_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self.convert(Path(tmp), [{"text": "Count two", "start": 0, "end": 2}])
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("word_timestamps", run.stderr)
            self.assertEqual(run.stdout, "")

    def test_invalid_word_times_are_identified_without_writing_output(self):
        for start, end in [(2, 1), ("soon", 2), (True, 2), (-0.1, 2), (1, float("nan"))]:
            with self.subTest(start=start, end=end), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                output = folder / "not-created.ass"
                run = self.convert(folder, [{"words": [
                    {"word": "Count", "start": start, "end": end},
                ]}], "-o", str(output))
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("segments[0].words[0]", run.stderr)
                self.assertFalse(output.exists())

    def test_zero_length_punctuation_and_literal_braces(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self.convert(Path(tmp), [{"words": [
                {"word": "{pause}", "start": 0, "end": 0.2},
                {"word": "!", "start": 0.2, "end": 0.2},
            ]}])
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn(r"{\k20}\{pause\}{\k0}!", run.stdout)


class WhisperLibraryTests(unittest.TestCase):
    def test_top_level_segment_list_and_silent_segment(self):
        segments = [
            {"text": "", "words": []},
            {"words": [{"start": 0, "end": 1, "word": "Hello"}]},
        ]
        result = convert_whisper_json_to_ass(json.dumps(segments))
        self.assertEqual(result.count("Dialogue:"), 1)
        self.assertIn(r"{\k100}Hello", result)

    def test_rejects_missing_or_misordered_timings(self):
        for data in [
            {"text": "no segments"}, {"segments": []},
            {"segments": [{"text": "oops", "words": []}]},
            {"segments": [{"words": [{"word": "a", "start": 1, "end": 1.5},
                                     {"word": "b", "start": 0.5, "end": 1}]}]},
        ]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                convert_whisper_json_to_ass(json.dumps(data))
