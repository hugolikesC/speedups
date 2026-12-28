# Strip local lows

`workload.cases(seed)["strip-local-lows"]` returns a tuple of 8-bit pixel
intensities and a list of batches. Each pixel belongs to one horizontal
scanline. Alternating linear ramps model uneven ridges. A shadow darkens
a quarter of the strip, and integer noise is added before clipping to
0–255. The generator uses a local `Random(seed)` and scales draws from
`random()` to select integers.

A fresh engine gets 10–12 survey batches of 56–76 windows each. The first
starts with the entire strip and an empty interval at its end. Other survey
windows span roughly 20–75% of the strip. Each remaining batch inspects one
random patch of 256–768 pixels with 24–72 windows of width 0–31. The scanline
has 5,120–6,656 pixels and the stream has 72–88 batches.

## Query

`special(pixels).apply(request)` takes a tuple of half-open intervals
`[left, right)` in zero-based scanline coordinates. It returns the lowest
intensity and its first original index for each window in order. Empty
windows give `(None, None)`. An empty batch gives `()`.

```python
from workload import special

strip = special((91, 7, 7, 53, 0))
assert strip.apply(((0, 4), (2, 4), (4, 4), (1, 5))) == (
    (7, 1), (7, 2), (None, None), (0, 4)
)
```

## Specialist

The engine packs the strip into bytes. For widths above 32 it first looks
for a zero among the first 256 pixels of the window. The first hit must be
the leftmost minimum. Without a hit, widths up to 64 use a direct minimum
and a search for its first occurrence.

The first unresolved wider query builds a sparse table of pairs
`(intensity, index)` over complete 32-pixel blocks. Each level combines two
adjacent spans of equal length. The two endpoint blocks are scanned only
inside the query. The intervening blocks form a nonempty range covered by
two possibly overlapping spans of the largest power of two that fits.
Lexicographic minimum is unchanged by overlap. The left fringe wins ties
with the interior, and the right fringe must be strictly lower to win.
If the interior contains a zero, both fringe scans can be skipped. The
initial probe ruled out any earlier zero in the left fringe.

Packing costs O(N) time and space. With B = floor(N/32) full blocks, the
optional table costs O(B log(B + 1)) time and space once. Apart from that
build, each window uses O(1) time and scratch space. A batch of Q windows
requires O(Q) output space. The engine retains no request history. The
specialist requires unsigned byte intensities. Even one long window without
an early black pixel can incur the full table construction cost.

## Replay

From this directory run `python3 -B check.py` with Python 3.10 or later.
The check compares both generated streams (seeds 1 and 2) and adversarial
strips with a left-to-right scan. It also checks interleaving, repeated
windows and retained answers after the engines are discarded.
