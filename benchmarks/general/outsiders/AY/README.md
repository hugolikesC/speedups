# Frame timestamps for edited clips

This application uses the `line` operation from trial AY. An editor needs
millisecond timestamps for every frame boundary in a cut. A source holds
the first boundary time, the last boundary time and the positive number of
frames between them. A cut retaining f frames requests f + 1 boundaries.
Each request starts at the same first frame. Trimming the tail preserves
the original clock. Changing playback speed or trimming the head would
require new inputs.

Timestamps use linear interpolation between integer anchors, rounded to
the nearest millisecond with ties toward positive infinity. For example,
30 frames from 1200 to 2200 ms give the first four boundary times
(1200, 1233, 1267, 1300). A batch returns one complete tuple per request,
including repeats, in the original order.

## Two export patterns

* **Ordinary** assembles a product demo from 12 to 15 shots. The master
  keeps all frames. A shorter edit omits some shots or trims their tails.
  A teaser takes one clock interval from selected shots.
* **Adverse** imports 80 to 104 takes. The first two timestamps determine
  each opening frame's duration. Expanded tiles also need the boundaries
  of the first three to eight frames. Most takes have only one request,
  and even a second request shares little work.

The generator uses whole intervals of 24, 25, 30, 50 or 60 frames per
1000 ms, or 30 frames per 1001 ms. Only timing metadata is present.
The original viewport example shuffles many lengths per source. Here
the batch preserves export order and gives each shot at most three cuts.
Different shots often have the same rate but different start times.

## Application control

The specialist finds each source's greatest requested length in the
supplied batch. For a whole number of milliseconds per frame it constructs
an integer range, with a separate case for a constant value. Otherwise
it reduces the signed time change over the span to a fraction p/q.
Advancing q frames adds exactly p milliseconds. Rounding commutes with
this integer shift, so successive differences repeat every q frames.
For the example above the repeating increments are 33, 34 and 33 ms.

The control builds that pattern once per reduced rate within the call,
accumulates from each shot's own start and slices the requested prefixes.
It computes short clocks directly when the pattern would be at least
as long as the answer. Unrelated rates and short cuts can leave little
reuse. Duplicate short cuts can also incur repeated slice copies.

For S sources, Q requests, M total boundary positions across the longest
prefixes and W positions across all replies, expected work is O(S + Q +
M + W) for bounded integers and ordinary dictionary hashing. Auxiliary
storage is O(S + M) plus the output. This includes setup for inactive
sources and pattern construction. The method needs a fixed rate per shot
and a complete batch.

Run `python3 -B check.py path/to/trial.py` under Python 3.10 or later.
The checks compare complete typed outputs against an independent formula
using both anchors, including signed slopes, ties, empty prefixes,
out-of-order cuts and retained replies.
