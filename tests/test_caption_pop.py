import unittest

from caption_pop import convert_srt_to_ass, parse_srt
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


if __name__ == "__main__":
    unittest.main()
