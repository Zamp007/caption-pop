import io
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from caption_pop import convert_srt_to_ass, parse_srt
from caption_pop.core import format_ass_time, hex_to_ass_colour, karaoke_text, Cue
from caption_pop.core import _wrap_breaks
from caption_pop.cli import main

SAMPLE = """1
00:00:00,000 --> 00:00:02,000
Olá, eu sou a Luna!

2
00:00:02,500 --> 00:00:04,000
Vamos viajar <i>para o futuro</i>?
"""


class ParseSrtTests(unittest.TestCase):
    def test_parses_cues_and_strips_tags(self):
        cues = parse_srt(SAMPLE)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].start_ms, 0)
        self.assertEqual(cues[0].end_ms, 2000)
        self.assertEqual(cues[1].text, "Vamos viajar para o futuro?")

    def test_skips_malformed_blocks(self):
        self.assertEqual(parse_srt("not a subtitle\n\n"), [])


class ConversionTests(unittest.TestCase):
    def test_ass_header_uses_vertical_resolution(self):
        result = convert_srt_to_ass(SAMPLE, preset="shorts")
        self.assertIn("PlayResX: 1080", result)
        self.assertIn("PlayResY: 1920", result)
        self.assertIn("Dialogue: 0,0:00:00.00,0:00:02.00", result)

    def test_karaoke_timing_sums_to_cue_duration(self):
        import re

        text = karaoke_text(Cue(0, 2000, "uma frase bem legal"))
        total = sum(int(value) for value in re.findall(r"\\k(\d+)", text))
        self.assertEqual(total, 200)

    def test_colour_conversion(self):
        self.assertEqual(hex_to_ass_colour("#FFD400"), "&H0000D4FF")
        with self.assertRaises(ValueError):
            hex_to_ass_colour("yellow")

    def test_time_format(self):
        self.assertEqual(format_ass_time(3_723_450), "1:02:03.45")

    def test_rejects_empty_input_and_unknown_preset(self):
        with self.assertRaises(ValueError):
            convert_srt_to_ass("")
        with self.assertRaises(ValueError):
            convert_srt_to_ass(SAMPLE, preset="cinema")


class WrappingTests(unittest.TestCase):
    def test_word_boundaries_and_spaces(self):
        self.assertEqual(_wrap_breaks("one two three four".split(), 7), {2, 3})
        self.assertEqual(_wrap_breaks("one two".split(), 7), set())
        self.assertEqual(_wrap_breaks("one two".split(), 6), {1})
        self.assertEqual(_wrap_breaks([], 7), set())

    def test_long_word_stays_intact(self):
        self.assertEqual(_wrap_breaks("a extraordinarily b".split(), 5), {1, 2})

    def test_wrap_preserves_word_timing(self):
        cue = Cue(0, 2000, "uma frase bem legal")
        unwrapped = karaoke_text(cue)
        wrapped = karaoke_text(cue, max_chars=9)
        self.assertIn(r"\N", wrapped)
        self.assertEqual(wrapped.replace(r"\N", " "), unwrapped)
        self.assertEqual(sum(map(int, re.findall(r"\\k(\d+)", wrapped))), 200)
        lines = re.sub(r"\{\\k\d+\}", "", wrapped).split(r"\N")
        self.assertEqual(lines, ["uma frase", "bem legal"])

    def test_wrap_is_opt_in(self):
        self.assertEqual(convert_srt_to_ass(SAMPLE, max_chars=None),
                         convert_srt_to_ass(SAMPLE))
        self.assertNotIn(r"\N", convert_srt_to_ass(SAMPLE))
        self.assertIn(r"\N", convert_srt_to_ass(SAMPLE, max_chars=10))

    def test_rejects_nonpositive_limit(self):
        for limit in (0, -1):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                convert_srt_to_ass(SAMPLE, max_chars=limit)

    def test_cli_max_chars(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "sample.srt"
            source.write_text(SAMPLE, encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main([str(source), "--max-chars", "10"]), 0)
            self.assertIn(r"\N", output.getvalue())
            error = io.StringIO()
            with redirect_stderr(error):
                self.assertEqual(main([str(source), "--max-chars", "0"]), 1)
            self.assertIn("positive integer", error.getvalue())


if __name__ == "__main__":
    unittest.main()
