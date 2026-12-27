"""Command-line interface for caption-pop."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import PRESETS, convert_srt_to_ass
from .whisper import convert_whisper_json_to_ass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="caption-pop",
        description="Turn SRT or word-timed Whisper JSON into animated karaoke captions (ASS) "
        "for Shorts, Reels and TikTok.",
    )
    parser.add_argument("input", help="input .srt file or word-timed Whisper .json file")
    parser.add_argument("-o", "--output", help="output .ass file (default: stdout)")
    parser.add_argument(
        "--preset", choices=sorted(PRESETS), default="shorts",
        help="frame preset (default: shorts)",
    )
    parser.add_argument("--font", default="Arial", help="font family name")
    parser.add_argument("--font-size", type=int, default=None, help="font size")
    parser.add_argument("--primary", default="#FFFFFF", help="unsung word colour")
    parser.add_argument("--highlight", default="#FFD400", help="sung word colour")
    parser.add_argument("--outline", default="#000000", help="outline colour")
    parser.add_argument("--version", action="version", version=__version__)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        source = Path(args.input)
        content = source.read_text(encoding="utf-8-sig")
        convert = (
            convert_whisper_json_to_ass
            if source.suffix.lower() == ".json" else convert_srt_to_ass
        )
        result = convert(
            content,
            preset=args.preset,
            font=args.font,
            font_size=args.font_size,
            primary_colour=args.primary,
            highlight_colour=args.highlight,
            outline_colour=args.outline,
        )
    except (OSError, ValueError) as error:
        print(f"caption-pop: {error}", file=sys.stderr)
        return 1
    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
    else:
        sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
