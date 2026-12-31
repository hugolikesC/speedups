# Searching nearby inventory bins

An office supply inventory lists one code per bin between pipe delimiters. A dash marks a vacant bin. The generator draws uniformly from eight codes and repeats each draw one to four times. In `|PEN|PEN|` both matches for `|PEN|` include the middle pipe, so a search must allow overlap.

Each view spans 32, 48, 64 or 96 bytes, capped by file length. It receives two to four distinct searches until the request budget runs out. A move has a one-in-six chance of choosing a fresh position. Otherwise the start shifts by up to 16 bytes before clipping to fit. Both boundaries can cut through fields. This model omits quoting and long searches.
