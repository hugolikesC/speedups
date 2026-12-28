# Share range reductions across queued revisions

A batch often asks for a report after each group of corrections. Knowing
the splice boundaries in advance lets us pass each requested source
occurrence to the scanner once on the shared path. Results remain in order,
including the result just before a deletion. This is an offline batch.
If later edits depend on a reply, end the batch there.

## Use

Run `python3 -B check.py` with Python 3.10 or newer. The checker finds
`trial.py` next to itself and needs only the standard library.

```python
from trial import direct, strong, optimized

events = (1, 2, -1, -3)
jobs = (
    ((), 0, 4),
    (((1, 3, (4,)),), 0, 3),
)
batch = ("flow", events, jobs)
assert direct(batch) == strong(batch) == optimized(batch) == ((-1, 3), (2, 5))
```

A payload is `(tag, initial, jobs)`. Each job is `(edits, lo, hi)`. Apply
each `(a, b, patch)` in order as a replacement of the current half-open
slice `[a,b)`, then report on `[lo,hi)` of the result. All offsets must be
valid. Use immutable tuples and patches of the same kind as the initial
data. The alternative single-splice form `(a, b, patch, lo, hi)` is also
accepted for an entire queue. All calls return a tuple of complete replies.

| Tag | Data | Reply for the selected window |
| --- | --- | --- |
| `flow` | Signed visitor changes | Net change and largest prefix sum, including the empty prefix |
| `lines` | Document bytes | LF count, lengths of the first and last lines and widest line in bytes |
| `peak` | Signed vibration samples | Largest absolute amplitude, zero for an empty window |
| `rejects` | Production result bytes | Number of nonzero reject codes |

`cases(seed)` supplies a corrected gate log, a departure board under revision,
a sensor recording with repairs to flagged impulses and a reverse audit of
disjoint production lots. Each workload contains eight observations.

## Strategies

* **Direct** applies edits to a private list or bytearray when needed and
  reduces each selection using built-ins.
* **Strong** keeps physical pages with cached results. A page holds up to
  128 numeric items or 4,096 bytes to allow large native byte scans.
  A cut invalidates the split page only. Other pages retain their summaries
  when an edit moves them. This incremental control computes each answer
  before processing the next edit list.
* **Optimized** builds one ordered list of source slices. A parallel array
  of live offsets supports binary search. Each slice has a bit per requesting
  revision. Splits pass earlier bits to both halves. Deletion makes the
  two live offsets coincide and clears only current and future bits.
  Inserted slices start with current and future bits. Each read clears its
  bit outside the selected window.

Filtering by a bit spells exactly that revision's selection, even for a
patch that is itself corrected later. Every slice with an interested reader
is reduced once. Groups of four successive requests fold common stretches
once before splitting into pairs. A pair appends each shared result to both
prefixes, preserving order even when the prefixes differ. The reduction must
depend only on the ordered contents, with an exact associative join for
adjacent slices. For visitor counts, shift the second peak by the first net
change. A text line can straddle a cut, so the first fragment's trailing
width must be joined to the second fragment's leading width.

Both reuse strategies bound possible sharing by tracking an interval that
contains surviving earlier reads. The bound is also capped by total requested
length minus the longest read. They fall back to direct execution below
64 potentially saved items per job plus 64 per edit, or below one eighth
of total volume rounded down. They also decline outside 2 to 16 jobs or
above 128 edits. These are heuristics. The disjoint lots pay the metadata
checks without saving a scan. Holes inside the interval can fool the bound.

## Costs and checks

For Q jobs and E edits the number P of source slices is at most
`1 + 2Q + 3E`. Binary searches locate cuts. Moving list entries and adjusting
offsets can take quadratic work in Q + E. Assembly costs O(QP) with
constant-cost joins. The optimized path stores O(P + Q) descriptors,
summaries and replies in addition to temporary scanner inputs. Inserting
the same value twice creates two occurrences. No cross-call index survives.

The checker reports total input units passed to scanners, scan calls and
ordered joins. A unit is an event, byte or sample. These counts exclude
planning and internal scanner passes. For example, the flow scanner uses both
`sum` and `accumulate`. All three public functions include discovery, edits,
assembly and cleanup. A small batch, an inexpensive scanner or highly
fragmented corrections can favor direct execution. The checks include a
separate direct oracle, arbitrary binary line breaks, negative values,
boundaries, empty windows, changing lengths and unique occurrence tags to
verify both order and exact coverage.
