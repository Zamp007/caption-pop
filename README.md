# caption-pop

Animated, word-by-word karaoke captions for vertical video — from a plain
`.srt` or `.vtt` file, with no dependencies.

`caption-pop` converts SRT or WebVTT subtitles into ASS subtitles where each word
lights up as it is spoken, sized and positioned for YouTube Shorts,
Instagram Reels and TikTok (1080×1920, with margins that keep captions
clear of each platform's buttons and description area).

It was born while producing *Luna e Pip*, a one-minute animated series in
Brazilian Portuguese, where every episode needed the same caption style —
and it is useful to anyone publishing captioned short-form video,
especially in languages that commercial caption tools serve poorly.

## Install

```bash
pip install caption-pop
```

Or run it straight from a clone (Python 3.10+):

```bash
PYTHONPATH=src python -m caption_pop.cli examples/example.srt -o captions.ass
```

## Usage

```bash
caption-pop episode.srt -o episode.ass --preset shorts
caption-pop episode.vtt -o episode.ass --preset shorts
caption-pop episode.srt -o episode.ass --preset tiktok --highlight "#00E5FF"
```

For WebVTT, caption-pop uses cue timings and text. Cue identifiers, positioning
settings, comments and styles are not carried over to the generated ASS.

Then burn the captions into the video with ffmpeg:

```bash
ffmpeg -i episode.mp4 -vf "ass=episode.ass" -c:a copy episode-captioned.mp4
```

### Presets

| Preset      | Frame     | Notes                                  |
| ----------- | --------- | -------------------------------------- |
| `shorts`    | 1080×1920 | YouTube Shorts safe margins (default)  |
| `reels`     | 1080×1920 | Instagram Reels safe margins           |
| `tiktok`    | 1080×1920 | TikTok safe margins                    |
| `square`    | 1080×1080 | Square feed video                      |
| `landscape` | 1920×1080 | Regular YouTube / 16:9                 |

### Options

- `--font`, `--font-size` — typeface and size
- `--primary` — colour of words not yet spoken (`#RRGGBB`)
- `--highlight` — colour of the word being spoken
- `--outline` — outline colour

### As a library

```python
from caption_pop import convert_srt_to_ass, convert_vtt_to_ass

ass = convert_srt_to_ass(open("episode.srt").read(), preset="reels")
ass = convert_vtt_to_ass(open("episode.vtt").read(), preset="reels")
```

## How it works

Each cue's duration is split across its words in proportion to word
length, then emitted as ASS `\k` karaoke timing. Longer words get more
time, which tracks natural speech better than an even split without
needing word-level timestamps from a speech recogniser.

## Roadmap

- [ ] Word-level timing input (Whisper JSON) for exact sync
- [ ] Two-line wrapping with a maximum characters-per-line option
- [ ] Preset gallery with preview images
- [x] WebVTT input
- [ ] Emoji-safe word splitting

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Good first contributions: a new preset, a translation of this README, or a
test case from a real-world SRT file that parses badly.

## License

[MIT](LICENSE)
