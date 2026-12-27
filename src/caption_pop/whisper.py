"""Word-timed Whisper JSON input. No speech recognition software is required."""

from __future__ import annotations

import json
from collections.abc import Iterator
from decimal import Decimal

from .core import _escape_ass, _render_ass


def _seconds(value: object, location: str) -> Decimal:
    if type(value) is int:
        value = Decimal(value)
    if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
        raise ValueError(f"{location}: expected non-negative seconds")
    return value


def _events(content: str) -> Iterator[tuple[int, int, str]]:
    data = json.loads(content, parse_float=Decimal)
    segments = data.get("segments") if isinstance(data, dict) else data
    if not isinstance(segments, list):
        raise ValueError("expected a Whisper JSON segments array")

    found = False
    for index, segment in enumerate(segments):
        loc = f"segments[{index}]"
        words = segment.get("words") if isinstance(segment, dict) else None
        if words == [] and not segment.get("text"):
            continue  # No speech in this segment.
        if not isinstance(words, list) or not words:
            raise ValueError(f"{loc}: missing word timings; transcribe with word_timestamps=True")

        starts = []
        tokens = []
        previous = Decimal(-1)
        latest_end = Decimal(0)
        for j, word in enumerate(words):
            pos = f"{loc}.words[{j}]"
            if not isinstance(word, dict) or not isinstance(word.get("word"), str):
                raise ValueError(f"{pos}: expected a word string")
            start = _seconds(word.get("start"), pos + ".start")
            end = _seconds(word.get("end"), pos + ".end")
            if start < previous or end < start:
                raise ValueError(f"{pos}: word times are out of order")
            previous = start
            latest_end = max(latest_end, end)
            # Quantize absolute boundaries once; rounding per-word lengths drifts.
            starts.append(int(start * 100))
            # Whisper's word includes its separator; do not add a space before
            # punctuation or between words in writing systems that omit spaces.
            text = word["word"].replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
            tokens.append(_escape_ass(text))

        # ASS \k highlights at the start of a syllable. Time until the next
        # onset includes any intervening silence, not just the spoken duration.
        end_cs = int(latest_end * 100)
        parts = [
            rf"{{\k{stop - start}}}{token}"
            for start, stop, token in zip(starts, starts[1:] + [end_cs], tokens)
        ]
        found = True
        yield starts[0] * 10, end_cs * 10, "".join(parts)

    if not found:
        raise ValueError("no word-timed Whisper segments found")


def convert_whisper_json_to_ass(
    content: str,
    preset: str = "shorts",
    font: str = "Arial",
    font_size: int | None = None,
    primary_colour: str = "#FFFFFF",
    highlight_colour: str = "#FFD400",
    outline_colour: str = "#000000",
) -> str:
    """Render one ASS dialogue event per segment using Whisper word timestamps."""
    return _render_ass(
        _events(content), preset, font, font_size, primary_colour,
        highlight_colour, outline_colour,
    )
