# When one certificate covers too many readers

**This is a niche optimization.** A shared validity interval works well
between thresholds. When a single lane fails at each step, rebuilding the
flat intersection can cost more comparisons than rescanning every lane.
A tree fixes that failure for sparse changes. A specialized event cursor
still wins the comparison count on the moving timeline.

## Transfer to an editing timeline

For each requested tick return the complete ordered tuple of cue descriptors,
with `None` in every inactive lane. Each active descriptor contains its lane
index and a value computed by 12 deterministic rounding stages. Every method
caches the descriptor on first use. All windows are half-open. The engine sees
one current integer tick in [0, 2³¹) and no future requests.

The generic interface accepts a positive lane count and a pure Boolean
`classify(i, less)` that only observes the tick through `less(cut)` for fixed
or branch-dependent integer cutoffs. True restricts the tick to values below
the cutoff, false to values at least that large. Their intersection preserves
the entire trace by induction in observation order. The classifier and all
other state must remain fixed. The cursor additionally requires a known
single nonempty window per lane. Only final answers are observable.

* **Scan** reevaluates every classifier on a changed tick and only updates
  changed keys. **Flat** specializes the original source gate to one scalar,
  omitting dynamic dictionaries and checking only the boundary in the
  direction of travel. A miss examines every leaf and rebuilds the gate.
* **Tree** stores intersections over balanced contiguous ranges of lanes.
  Descend only where a bound fails. Retrace each failed leaf even on an
  equal Boolean result, then repair ancestors. Both children contain the
  previous tick, so one directional comparison suffices at every node.
  Left-first traversal preserves order. For W lanes and k failed leaves
  the probe count is at most min(2W − 1, 1 + 2k ceil(log₂ W)).
* **Pair** caches two whole intervals and their complete replies in insertion
  order. A miss retraces all lanes, comparing against the last filled row.
  A hit returns its stored tuple without copying. This competitor needs the
  same information as the generic methods.
* **Cursor** sorts both endpoints once, finds its starting rank by binary
  search and moves across events in either direction. Two crossings of one
  lane cancel. It processes odd crossings by increasing lane index, sorting
  small sets and scanning all lanes above one eighth density.

## Results including setup

Run `python3 -B independent.py` with CPython 3.10+. Each row combines seeds
113 and 307, two initializations and 192 updates on 256 lanes. The tied
stress case deliberately repeats identical input across seeds. The script
prints setup and update counts separately. These totals count integer order
comparisons on source reads, bound tightening, interval probes, sort keys,
cursor searches and both endpoints of each intersection. Counts below were
obtained on CPython 3.15.0. Built-in sort comparison counts can vary.

| Trace | Scan | Flat | Tree | Pair | Cursor |
|---|---:|---:|---:|---:|---:|
| Walk across one start per step | 58,976 | 150,076 | 9,148 | 217,656 | 8,924 |
| Quiet motion inside one region | 74,690 | 2,752 | 2,752 | 2,944 | 8,988 |
| Jump across every window | 74,240 | 296,764 | 345,532 | 5,592 | 106,844 |
| Tied windows toggling together | 74,240 | 296,764 | 345,532 | 5,592 | 54,404 |
| Scrub among overlapping clips | 69,617 | 86,292 | 13,322 | 98,748 | 10,042 |

On the walk, flat and tree each spend 2,044 setup comparisons and retrace
192 lanes during updates. Tree reduces update probes from 49,344 to 3,264
and intersections from 48,960 to 1,536, but increases interval stores from
384 to 1,728. Cursor spends 8,540 comparisons in setup and 384 in updates,
crossing 192 events. Its 6,496 extra setup comparisons versus tree are
recovered after 186 combined one-crossing updates at 35 comparisons saved
per update on this trace. All five methods copy 49,152 reply references and
run 2,304 payload stages during those updates.

On jumps no answer changes, yet tree retraces all 49,152 lanes because
every branch changes. Pair retraces 512 lanes, once per seed. On tied
windows pair copies 512 update references versus 49,152 for tree. For
recurrent distant regions, try a two-reply cache first. For dense novel
changes, a plain scan avoids index maintenance. No online choice is assumed.

## Cost boundary and checks

The comparison subtotal excludes shared tick equality and direction checks,
control flow, Boolean key tests, allocation, set operations and result work.
The script separately reports classifier calls, key comparisons, interval
stores, output writes, stage calls and tuple reference copies. Each cursor
crossing costs a membership check and set mutation. The order column counts
candidate indices inspected when publishing in order. Sorting uses one
temporary comparison key per event or sparse candidate. These operation
counts give no elapsed-time guarantee.

All variants retain O(W) references for the row, current answer and payload
cache. Flat adds W + 1 intervals. Tree uses 2W − 1 intervals in a 4W-slot
array and logarithmic stack space. Pair retains up to two reply tuples and
their bounds. Cursor retains 2W events plus up to W temporary lane indices.
A new materialized tuple costs W references even for one changed lane.

Checks compare complete tuples with a direct window oracle, verify increasing
write order and recheck saved answers after engine destruction. They include
all 16 ordered transitions on four tiny ticks, repeated ticks, tied starts
and ends, uneven trees and a branching predicate with two active regions.
The generic improvement is a range-intersection tree, drawing on standard
segment trees, dependency tracing and ordered event sweeps. No novelty claim
is intended.
