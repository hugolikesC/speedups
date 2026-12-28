# Highlight three render passes for animation review

A coordinator receives a complete set of revised queue sheets. The
review panel highlights the three waiting passes most likely to miss
their review window. Each highlight contains a zero-based sheet number,
a half-open character span for the entire job line excluding the newline,
and the job identifier with its version.

```text
WAIT SQ001-SH010-paint-v01 frames=1001-1031 sample=20s slots=2 due=5m
```

The frame range is inclusive. Each available slot handles one frame
per wave. In this example 31 frames require 16 waves of 20 seconds,
so the estimate exceeds the five-minute allowance by 20 seconds.
The panel rounds signed lateness up to a whole number of five-minute
intervals. This puts the example in band one. Larger bands come first.
Ties follow sheet order and then line order. Early jobs remain eligible.

## From text to highlights

The search matches complete `WAIT` lines and captures the job identifier,
first and last frame, sample seconds per frame, slot count and minutes
remaining. A refresh supplies all current sheets together. Unchanged
sheets can reuse their matches.

The map receives just the five numeric captures in match order. It
estimates signed lateness in seconds. Different passes with identical
settings can share this calculation. The next stage converts seconds
to review bands, and the ranking returns three positions in the flattened
match list. Duplicate settings keep separate positions.

A note inserted above a job can move its highlight without changing
its rank. The example therefore computes cumulative match counts for
the current sheets and looks up the winning identifiers and spans anew.
Choosing the rightmost start at or before each position skips empty
sheets. The ordinary Python path uses the same expression and scoring
rules with a stable sort.

## Inputs and limits

Each stream contains 18 snapshots of five sheets. Local edits change
a review note, start a pass or queue a revision on one sheet. Turnover
brings a new set of sequences at every refresh. Parsing, storing capture
records and building ranking inputs can dominate when sheets seldom
repeat or estimates are cheap.

The input uses newline-separated text with the fixed format above,
ascending or single-frame ranges, positive sample costs and slot counts,
and at least three waiting passes per refresh. Estimates assume immediate
starts, independent slots and equal frame costs. The example highlights
jobs for review without changing the queue.
