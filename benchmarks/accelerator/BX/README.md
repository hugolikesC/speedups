# Offline paint search in a hobby store

A shopper has selected a patina teal for a model. As they change shelf filters,
the offline catalog shows a match badge beside each paint listing. The shelf
already has a display order. A tin and a refill can have the same swatch and
each needs its own badge. This is a simple search heuristic for screen colors.
It does not predict the appearance of a dried paint sample.

## Input and answer

Each frame is one shelf. There are no changing fields. The low three bytes of
each item are red, green and blue in that order, with blue least significant.
Higher bits are ignored. Subtract 64, 140 and 144 from the respective channels,
square the differences and add them, counting green twice. This gives the raw
score. Subtract its integer square root from 100 and clamp the result at zero.
The frame answer contains every badge in input order, including repeats.

For example, a swatch of (67, 140, 148) differs by (3, 0, 4). The score is 25
and the badge is 95. A score of 26 also yields 95. Scores of 10,000 and above
all yield zero.

Each stream contains 28 shelves.

* Ordinary shelves have 32 staples, 80 to 112 choices from a shared pool of
  144 popular listings, 4 to 12 extra package variants and 64 to 96 fresh
  selections. The display order is shuffled. Each new paint draw has a
  three-in-four chance of being within 45 levels of the target in each channel.
  The remaining draws cover the full RGB cube.
* Adverse shelves show custom mixes. Four staples stay visible. Each of 14 to
  20 rows starts with a new base within 60 levels of the target per channel.
  Eleven more swatches move towards either white or black in steps of 1/32 of
  the original difference, rounding each channel to nearest with ties up.
  Repeated component values are common even when complete colors seldom recur.

## Exact shortcut

At the start of each request the specialist builds three tables of 256 weighted
squares and a 30,001-byte badge table. Each square is capped at 10,000 after
weighting. If a term is capped, the original and capped sums both reach the
zero-badge threshold because every term is nonnegative. Otherwise the sum is
unchanged. The largest table index is therefore 30,000. For every integer d
from 0 through 99, precisely 2d + 1 consecutive scores starting at d squared
have integer square root d. Writing that many copies of 100 minus d fills the
first 10,000 entries exactly. The remaining 20,001 entries are zero.

A lookup extracts three bytes, adds three table entries and indexes the badge
table. A request-local cache also stores complete item-to-badge results. The
first shelf warms this cache. If more than half the lookups on a later cached
shelf miss, the next shelf bypasses the cache. Consecutive high-miss probes
increase the number of skipped shelves to 3, 7, 15 and so on. A probe with at
least half hits resets this delay. Skipped shelves use the same exact lookup
and leave stored entries intact. Mapping either function over the original
sequence preserves positions and duplicates.

## Transfer and limits

A runtime could recognize independent small integer projections in a pure
expression and tabulate each contribution separately. When it can also prove
a constant output beyond a threshold, nonnegative contributions allow capping
before addition. This shares work among previously unseen combinations.
It requires proof of the final transform and of the value bounds. Negative
contributions could undo a large positive term. Exposing raw scores would
also invalidate this clipping rule. Changes to the target or rules would
require rebuilding affected tables and invalidating dependent cached replies.

Setup is paid on every request and can outweigh savings for short streams.
The complete-item cache can store up to one entry per distinct item seen on
cached shelves. Backoff limits insertions on consistently cold streams but
can miss a return to high reuse. Its thresholds are heuristics. Neither the
cache policy nor correctness depends on the generator or the shelf count.

Run `python3 -B check.py` for both streams on seeds 1 and 2, independent
threshold checks, a worked example, channel sweeps, signed inputs and reordered
shelves. The checks compare complete results with fresh direct evaluation.
