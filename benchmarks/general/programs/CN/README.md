# Sharing previews across setting changes

Each job gives `(operation, fixed_data, initial_settings, edits)`. Apply each
`(field, value)` assignment in order and observe the preview immediately.
Return `(all_previews, final_settings)`, both tuples. A job starts cold.
Repeated answers can share storage because values are immutable.

* **lines** wraps a sequence of word lengths. The answer is the tuple of
  exclusive word ends. Field 0 selects one of three widths in fields 1–3.
  Field 4 chooses no continuation indent or one of the indents in 5–6.
* **servers** assigns ordered arrival and duration pairs to the earliest
  available worker, breaking ties by worker number. Emit every worker and
  finish time. Field 0 selects a pool, 1–3 hold staff counts and 4 enables
  an extra worker with the selected start time from 5–7.
* **gray** quantizes a strip of grayscale bytes. Field 0 selects an interval
  count from 1–3. Fields 4 and 6 enable the offset in 5 and the fraction of
  the last rounding error carried forward in 7, in eighths.
* The adverse job sweeps distinct page widths, challenging cache setup.

The first three jobs edit active and inactive settings. The immutable
work stays the same across previews. Settings are small integers with
valid selectors, fitting words, positive worker and interval counts and
nonnegative arrivals, durations and worker start times.

## Methods

`direct` computes the full preview after each edit. `strong` remembers which
fields the previous calculation read. A write outside that set or a write
of the current value leaves the answer valid. Otherwise it consults a
dictionary keyed by the entire settings tuple, retaining the answer and
its own read set on every miss.

`optimized` has the same last-answer check. It learns a decision tree
instead of materializing full keys. Each node names the next field to
read. Its edges are observed integer values. A leaf stores a reply and
the mask of fields used. A missing edge runs the original calculation
with a reader that extends the tree. Both caches switch to direct replay
if all first twelve edits required computation.

For a deterministic pure preview, identical reads so far imply the
same next read or the same answer. Thus a reached leaf is valid even
if inactive settings differ. Each call builds its own tree. Results
are never shared between jobs. The method requires that the only
changing inputs are indexed reads and that observing a preview by value
is sufficient. It needs no future edits.

For example, in this four-word paragraph the first edit changes an
inactive indent. The second activates it. The third restores the original
style while keeping the edited indent.

```python
from trial import optimized

job = ("lines", (4, 4, 4, 4), (0, 10, 12, 16, 0, 2, 3),
       ((5, 3), (4, 1), (4, 0)))
assert optimized(job) == (((2, 4), (2, 3, 4), (2, 4)),
                          (0, 10, 12, 16, 0, 3, 3))
```

## Costs and checks

For Q edits, S settings and at most R reads per calculation, all methods
pay for Q reply positions and O(S) state setup and finalization. The
fallback also slices up to Q remaining edit references once. Count
the work and retained answers of actual calculations separately. With
bounded integers, small masks and average constant dictionary access,
a last-answer hit costs O(1). Other cache lookups cost O(S) for the
snapshot or O(R) for the tree. Misses also record O(R) reads. For M
misses the corresponding metadata takes O(MS) or O(MR) space. Cleanup
is part of each call. Repeated settings help most when equivalent paths
recur among many different full configurations. Tiny calculations, long
read paths and little reuse can favor simpler code. The early exit can
also miss later reuse. If an application already exposes the exact tuple
of active parameters, a dictionary keyed by that tuple may be cheaper.

Run `python3 -B check.py` here with Python 3.10+. Checks cover both seeds,
hand-computed results, branch changes, empty and repeated requests,
changing active settings, the fallback boundary and saved replies.
