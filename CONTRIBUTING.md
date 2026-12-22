# Contributing to caption-pop

Thanks for helping! This project is small on purpose: one job (SRT →
animated ASS captions), no dependencies, readable code.

## Development setup

```bash
git clone https://github.com/Zamp007/caption-pop.git
cd caption-pop
PYTHONPATH=src python -m unittest discover -s tests -v
```

No packages to install — the library and tests use only the standard
library (Python 3.10+).

## Good first contributions

- A new frame preset (with the safe-margin reasoning in the PR)
- A translation of the README
- A failing test from a real SRT file, plus the fix
- Preview images for the preset gallery

## Pull requests

1. Keep changes focused; one idea per PR.
2. Add or update tests for behaviour changes.
3. Run the test suite before opening the PR.
4. Describe *why* in the PR, not only *what*.

## Reporting bugs

Include the smallest SRT snippet that reproduces the problem, the command
you ran, and what you expected. Please remove anything private from your
subtitle file first.
