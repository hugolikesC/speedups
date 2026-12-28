# Meter floor

`cases(seed)["meter-floor"]` returns a tuple of 4,096 synthetic integer
level summaries and a list of 82 requests. A local `Random(seed)` supplies
each bounded choice through `int(rng.random() * limit)`. The initial level
is in 0–15. Each level holds for 3–9 frames, then moves by −2 to +2,
clamped to 0–15. The last hold ends at the frame limit.

An idle redraw and a set of cursor probes precede 80 display redraws.
Each redraw starts at a randomly chosen valid frame and covers 60–76
adjacent columns of a common width of 24–48 frames. Holding each level
for several frames creates frequent ties.

`special(spec).apply(request)` returns the minimum level and its first
absolute frame index for each half-open interval, in request order.
An empty interval yields `(None, None)`. For example,

```python
from workload import special

meter = special((7, 4, 4, 6, 2))
assert meter.apply(((0, 4), (2, 4), (0, 5), (5, 5))) == (
    (4, 1), (4, 2), (2, 4), (None, None)
)
```

## First strictly lower frame

Scan right to left. Each frame stores a link to the first strictly lower
frame on its right, or N if none exists. Equal neighbors share a link.
A lower neighbor is the answer to the link search. For a higher neighbor,
follow its links until reaching a lower level or N. Each jump skips only
levels at least as high as the frame being left.

These links form a monotone stack. Each index enters once and can be
removed from the active chain only once, so building the links and
immutable answer pairs takes O(N) time and space. A query follows links
from its left endpoint while the next frame is inside the interval.
Every jump finds a new record low, keeping the earliest index on ties.
With K distinct levels, each nonempty interval visits at most K frames
(here at most 16). A strictly decreasing input with unbounded K can
require a visit to every frame in the interval. A batch of Q intervals
uses O(Q) output space. The engine retains no request history.

## Replay

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The checks compare both seeds (1 and 2) and adversarial arrays against
a direct scan, including interleaved calls and retained replies.
