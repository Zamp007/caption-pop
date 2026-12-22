import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

import caption_pop
from caption_pop import convert_srt_to_ass, parse_srt
from caption_pop.cli import main
from caption_pop.core import format_ass_time, hex_to_ass_colour, karaoke_text, Cue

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


WEBVTT = """WEBVTT examples

NOTE This is not a caption.
It can mention 00:01.200 --> 00:02.500.

STYLE
::cue { color: lime; }

REGION
id:top

opening
00:01.200 --> 00:02.500 align:start
Hello <b>there</b>
&amp; goodbye

01:00:00.010 --> 01:00:01.250
One hour later
"""


class WebVttTests(unittest.TestCase):
    def test_header_timestamps_settings_and_text(self):
        content = "\ufeff" + WEBVTT.replace("\n", "\r\n")
        self.assertEqual(
            caption_pop.parse_vtt(content),
            [
                Cue(1200, 2500, "Hello there & goodbye"),
                Cue(3_600_010, 3_601_250, "One hour later"),
            ],
        )

    def test_skips_bad_cues_but_keeps_following_valid_cue(self):
        content = (
            "WEBVTT\n\n"
            "00:02.000 --> 00:01.000\nReversed\n\n"
            "00:60.000 --> 01:01.000\nInvalid seconds\n\n"
            "00:01.000 --> 00:02.000extra\nInvalid end\n\n"
            "00:04.000\t-->\t00:05.000\nRecovered\n"
        )
        self.assertEqual(
            caption_pop.parse_vtt(content), [Cue(4000, 5000, "Recovered")]
        )
        self.assertEqual(caption_pop.parse_vtt("MISSING HEADER\n\n" + content), [])

    def test_cli_writes_ass_to_stdout_and_output_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "episode.VTT"
            path.write_text(WEBVTT, encoding="utf-8-sig")
            output, errors = StringIO(), StringIO()
            with redirect_stdout(output), redirect_stderr(errors):
                result = main([str(path)])
            self.assertEqual(result, 0, errors.getvalue())
            text = output.getvalue()
            dialogue = next(line for line in text.splitlines() if line.startswith("Dialogue:"))
            self.assertIn("Dialogue: 0,0:00:01.20,0:00:02.50", dialogue)
            self.assertEqual(sum(map(int, re.findall(r"\\k(\d+)", dialogue))), 130)
            destination = path.with_suffix(".ass")
            with redirect_stdout(StringIO()):
                self.assertEqual(main([str(path), "-o", str(destination)]), 0)
            self.assertEqual(destination.read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
