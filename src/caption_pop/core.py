"""Convert SRT and WebVTT subtitles into word-by-word karaoke ASS captions.

The output is designed for vertical short-form video (YouTube Shorts,
Instagram Reels and TikTok): large type, a strong outline, and margins
that keep captions clear of the platform UI at the bottom of the frame.
No third-party dependencies.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from html import unescape

PRESETS = {
    # name: (play_res_x, play_res_y, font_size, margin_v, margin_lr)
    "shorts": (1080, 1920, 72, 360, 70),
    "reels": (1080, 1920, 72, 380, 70),
    "tiktok": (1080, 1920, 72, 400, 70),
    "square": (1080, 1080, 64, 140, 60),
    "landscape": (1920, 1080, 56, 90, 80),
}

_TIME_RE = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})"
)
_TAG_RE = re.compile(r"<[^>]+>")
_VTT_TIMESTAMP = r"(?:[0-9]{2,}:)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}"
_VTT_TIMING_RE = re.compile(
    rf"({_VTT_TIMESTAMP})[ \t]+-->[ \t]+({_VTT_TIMESTAMP})(?:[ \t]+[^\n]*)?"
)


@dataclass(frozen=True)
class Cue:
    start_ms: int
    end_ms: int
    text: str

    @property
    def duration_ms(self) -> int:
        return max(0, self.end_ms - self.start_ms)


def _to_ms(hours: str, minutes: str, seconds: str, millis: str) -> int:
    return (
        int(hours) * 3_600_000
        + int(minutes) * 60_000
        + int(seconds) * 1_000
        + int(millis.ljust(3, "0"))
    )


def parse_srt(content: str) -> list[Cue]:
    """Parse SRT text into cues, skipping malformed blocks."""
    cues: list[Cue] = []
    blocks = re.split(r"\n\s*\n", content.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        time_index = next(
            (i for i, line in enumerate(lines) if _TIME_RE.search(line)), None
        )
        if time_index is None:
            continue
        match = _TIME_RE.search(lines[time_index])
        assert match is not None
        start = _to_ms(*match.groups()[:4])
        end = _to_ms(*match.groups()[4:])
        text = " ".join(lines[time_index + 1 :])
        text = _TAG_RE.sub("", text).strip()
        if text and end > start:
            cues.append(Cue(start, end, text))
    return cues


def _vtt_time_ms(timestamp: str) -> int:
    clock, millis = timestamp.split(".")
    parts = clock.split(":")
    if len(parts) == 2:
        parts.insert(0, "0")
    hours, minutes, seconds = parts
    return _to_ms(hours, minutes, seconds, millis)


def parse_vtt(content: str) -> list[Cue]:
    """Parse WebVTT captions, skipping non-cue and malformed blocks."""
    content = content.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    header, *blocks = re.split(r"\n(?:[ \t]*\n)+", content)
    signature = header.split("\n", 1)[0]
    if not re.fullmatch(r"WEBVTT(?:[ \t].*)?", signature) or "-->" in signature:
        return []

    cues = []
    for block in blocks:
        lines = block.split("\n")
        if re.match(r"NOTE(?:[ \t]|$)", lines[0]):
            continue
        # A cue may have one identifier line before its timing line.
        index = 0 if "-->" in lines[0] else 1
        if index >= len(lines):
            continue
        match = _VTT_TIMING_RE.fullmatch(lines[index].strip())
        if match is None:
            continue
        start, end = map(_vtt_time_ms, match.groups())
        text = _TAG_RE.sub("", " ".join(line.strip() for line in lines[index + 1 :]))
        text = unescape(text).strip()
        if text and end > start:
            cues.append(Cue(start, end, text))
    return cues


def format_ass_time(ms: int) -> str:
    """Format milliseconds as ASS time ``H:MM:SS.cc``."""
    ms = max(0, ms)
    centiseconds = (ms // 10) % 100
    seconds = (ms // 1000) % 60
    minutes = (ms // 60_000) % 60
    hours = ms // 3_600_000
    return f"{hours}:{minutes:02d}:{seconds:02d}.{centiseconds:02d}"


def hex_to_ass_colour(value: str) -> str:
    """Convert ``#RRGGBB`` to ASS ``&H00BBGGRR``."""
    cleaned = value.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", cleaned):
        raise ValueError(f"expected a #RRGGBB colour, got {value!r}")
    red, green, blue = cleaned[0:2], cleaned[2:4], cleaned[4:6]
    return f"&H00{blue}{green}{red}".upper()


def _escape_ass(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def karaoke_text(cue: Cue) -> str:
    """Return cue text with ASS ``\\k`` timing per word.

    Each word's share of the cue duration is proportional to its length,
    which tracks natural speech better than an even split.
    """
    words = cue.text.split()
    if not words:
        return ""
    total_chars = sum(len(word) for word in words)
    total_cs = max(len(words), round(cue.duration_ms / 10))
    parts: list[str] = []
    allocated = 0
    for index, word in enumerate(words):
        if index == len(words) - 1:
            centiseconds = max(1, total_cs - allocated)
        else:
            centiseconds = max(1, round(total_cs * len(word) / total_chars))
            allocated += centiseconds
        parts.append(rf"{{\k{centiseconds}}}{_escape_ass(word)}")
    return " ".join(parts)


def convert_srt_to_ass(
    content: str,
    preset: str = "shorts",
    font: str = "Arial",
    font_size: int | None = None,
    primary_colour: str = "#FFFFFF",
    highlight_colour: str = "#FFD400",
    outline_colour: str = "#000000",
) -> str:
    """Convert SRT content to a complete ASS subtitle document."""
    return _convert_to_ass(
        content, parse_srt, "SRT", preset, font, font_size,
        primary_colour, highlight_colour, outline_colour,
    )


def convert_vtt_to_ass(
    content: str,
    preset: str = "shorts",
    font: str = "Arial",
    font_size: int | None = None,
    primary_colour: str = "#FFFFFF",
    highlight_colour: str = "#FFD400",
    outline_colour: str = "#000000",
) -> str:
    """Convert WebVTT caption text to ASS, without carrying over cue styling."""
    return _convert_to_ass(
        content, parse_vtt, "WebVTT", preset, font, font_size,
        primary_colour, highlight_colour, outline_colour,
    )


def _convert_to_ass(
    content: str,
    parse_cues: Callable[[str], list[Cue]],
    format_name: str,
    preset: str,
    font: str,
    font_size: int | None,
    primary_colour: str,
    highlight_colour: str,
    outline_colour: str,
) -> str:
    if preset not in PRESETS:
        raise ValueError(
            f"unknown preset {preset!r}; choose from {', '.join(sorted(PRESETS))}"
        )
    cues = parse_cues(content)
    if not cues:
        raise ValueError(f"no valid {format_name} cues found")

    res_x, res_y, default_size, margin_v, margin_lr = PRESETS[preset]
    size = font_size or default_size
    primary = hex_to_ass_colour(primary_colour)
    highlight = hex_to_ass_colour(highlight_colour)
    outline = hex_to_ass_colour(outline_colour)

    # In ASS karaoke, PrimaryColour is the sung/highlighted colour and
    # SecondaryColour is the colour before a word is sung.
    header = f"""[Script Info]
Title: caption-pop
ScriptType: v4.00+
PlayResX: {res_x}
PlayResY: {res_y}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CaptionPop,{font},{size},{highlight},{primary},{outline},&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = [
        "Dialogue: 0,{},{},CaptionPop,,0,0,0,,{}".format(
            format_ass_time(cue.start_ms),
            format_ass_time(cue.end_ms),
            karaoke_text(cue),
        )
        for cue in cues
    ]
    return header + "\n".join(events) + "\n"
