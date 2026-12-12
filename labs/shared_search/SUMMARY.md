# Search both ends and cover each position once

Imagine looking for an error in an uncompressed log. It might be in
the newest entries or near the beginning. Searching from the front
helps in the second case. Searching backward helps in the first. Running
two independent searches in turns can waste nearly twice the work when
the error is absent, because each eventually crosses ground already
covered by the other.

A small Python scheduler removes that duplication. Both searches share
one interval of positions still to check. When the left search finds
nothing in its next block, the interval shrinks from the left. The right
search does the same from the other end. Either can report success.
When the interval is empty, the answer is no. The scheduler needs only
a few counters, even for millions of possible positions.

This works when both procedures answer the same question on any requested
range. It is useful for finding out whether a match exists. A caller
needing the earliest match would have to check for earlier hits before
accepting one from the right.

## What the numbers show

A generated 2 MiB log contained 32,768 request records. When a ten-byte
error marker was about 64 KiB from the end, ordinary Python byte-string
containment took a median 1,011.833 microseconds. The shared search took
85.625 microseconds, an 11.82-fold speedup. Knowing the direction in
advance was even better. A single native reverse search took 34.459
microseconds.

With no marker, the independent searches offered 4,128,759 possible
starting positions to their callbacks. The shared search offered all
2,097,143 possible starts exactly once. Elapsed time fell from 2,112.625
microseconds for the independent strategy to 1,068.000 for the shared
one. Native containment took 1,064.625 microseconds. The small difference
between those last two times can easily vary on another run.

There were real losses. For an early hit the shared approach took
53.458 microseconds versus 35.958 for direct containment. Two other
tests looked for a timestamp out of order and a catalog item belonging
to a selected set. Late hits ran 9.21 and 7.21 times as fast as the
direct checks. With no hits, the shared searches took roughly 12% and
29% longer. Slice creation and Python callbacks still cost time.

Weighting the right side three to one cut the late marker search to 52.041
microseconds. The early token search then took 180.875 microseconds,
so the input mix matters.

## Why a boundary cannot hide a hit

For text or binary data, each position represents a possible token start.
A block gets enough extra bytes on the right to check its final possible
start. A ten-byte token needs nine extra bytes. Neighboring blocks can
read the same bytes near a boundary, but they never own the same start.
For timestamp checks, each position represents one adjacent pair.

Blocks start small to catch early hits and double after each pair of
turns up to a fixed limit. Equal weights alternate directions. Giving
the right side three times the weight gives it three of every four
turns. At any point each side is within half a turn of its ideal share.
These guarantees concern assigned work. Actual time also depends on
how quickly each callback can process a block.

## Run it locally

Use Python 3.9 or later and the standard library. From this directory,
run the following commands.

```sh
python3 check.py
python3 bench.py --report benchmark.json
python3 bench.py --json > local-results.json
```

The checks cover every singleton hit and a miss across 1,680 schedules
and lengths, along with binary boundary cases and the two other domains.
The recorded timings came from 21 shuffled rounds on an arm64 Mac after
two warm-ups. They include per-query setup and answer checks. Small
inputs use direct checks to avoid most scheduling overhead. The input
and reusable policy settings are prepared before timing. See
[README.md](README.md) for the callback contract, work bounds, examples
and all measured baselines.