# Use the last answer to check only the writes

A script often computes a result, applies a few corrections and computes
the same thing again. Sometimes the result itself says which inputs still
matter. A ranked list gives its cutoff. A schedule gives the permissible
delay on each dependency. Neither requires saving a list of everything read.

`revise` in `experiment.py` takes the ordinary first answer as its only
persistent evidence. Even when the first call reads every row, a later call
can inspect just the replaced slots. There is no training run, input index,
snapshot, trace or separate pass to construct a proof.

```python
from experiment import preview, revise, same_line

lines = [b"section"] * 32
answer = preview(lines)
answer = revise(lines, answer, [(7, b"section # note")], preview, same_line)
assert lines[7] == b"section # note"
assert answer == preview(lines)
```

The final assertion is a cross-check. It can be omitted in use.

## Contract and proof

The caller owns a fixed-length list of immutable rows and an immutable
answer `A = F(rows)`. `F` is deterministic and pure, with fixed query
parameters. An edit batch is a sized sequence of zero-based index and value
pairs, independent of the list. Apply them in order, including repeated
indices. Only the answer after the batch is requested. Each intermediate
list must be valid. There are no unreported writes or hidden inputs.

Supply a cheap, pure predicate `preserves` with this implication for **every**
valid list `x` and replacement `v` at `0 <= i < len(x)`.

```text
preserves(F(x), i, x[i], v)  implies  F(x with slot i set to v) = F(x)
```

The method reads the slot just before each write. If the predicate
accepts, the original answer remains exact by induction. If it rejects, the
method stops testing, applies all remaining writes and recomputes once. A
rejected proof can still leave the answer unchanged. Equality includes every
output item and its position. Object identity is outside the contract.

This condition is stronger than testing each edit in isolation on the initial
list. Suppose two parallel delays of 10 jointly determine a start time.
Reducing either to 9 alone preserves 10. Reducing both gives 9. The schedule
predicate below conservatively rejects a decrease to either tight constraint.

## Three sufficient tests

* **Text preview.** Each byte line contributes its content before the first
  `#`, stripped of surrounding whitespace. Join all contributions in order
  with a newline, keeping empty lines. If both versions of an edited line
  have identical contributions, the entire byte string stays exact.
* **Nearest points.** Return the first `k` pairs of squared distance and slot
  ID in sorted order, for integer points and fixed `k >= 0`. The previous last
  pair is the cutoff. A key can stay equal or stay strictly beyond that
  cutoff. No selected key can disappear and no outsider can enter. For zero
  requested points the empty result is unconditional. Comparing distances
  alone would let an earlier ID displace a later one at the same distance.
* **Dependency schedule.** For vertices numbered in topological order, each
  edge `(u, v, w)` has `u < v` and a nonnegative integer delay. Visit edges in
  nondecreasing destination order. Each ready time is the maximum of zero and
  all incoming ready times plus their delays. Preserve the endpoints. If an
  old delay is strictly below `ready[v] - ready[u]`, it may change up to that
  bound. Every previous maximum still has its support, and no new term beats
  it. Induction over vertices proves the full vector remains exact. Checking
  a changed edge needs just its two times. A changed endpoint causes a rebuild.

For example, all the tight edges together suffice to support the old
schedule, provided no new delay exceeds its bound. The algorithm never
lists those edges. It checks tightness only for edges being changed.

## Accounting

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+
and the standard library. The direct method applies every batch and runs the
same full computation. A second baseline uses the same admission rule with
whole-row equality per write. All three compare the complete answer sequence
and final input list. The experiment counts work without timing it.

The first call is included in each column. The three numbers in a cell are
direct execution, whole-row equality and the result predicate.

| Script | Calls | Writes | Full computations | Rows visited in full computations | Old rows probed | Output units built |
| --- | ---: | ---: | --- | --- | --- | --- |
| Preview | 2 | 3 | 2 / 2 / 1 | 2,048 / 2,048 / 1,024 | 0 / 1 / 3 | 20,478 / 20,478 / 10,239 bytes |
| Nearest five | 3 | 5 | 3 / 3 / 2 | 3,072 / 3,072 / 2,048 | 0 / 2 / 4 | 15 / 15 / 10 pairs |
| Readiness | 4 | 6 | 4 / 4 / 2 | 2,048 / 2,048 / 1,024 | 0 / 3 / 6 | 1,028 / 1,028 / 514 times |

Each probe adds one old-slot lookup and a predicate call. Whole-row equality
compares the two rows. The preview predicate normalizes two lines and compares
them. Including those six extra line transformations, it feeds 18,533 bytes
to normalization versus 36,857 directly. The spatial predicate computes two
keys and reads the cutoff, giving 2,056 distance calculations versus 3,072.
The schedule runs 1,024 edge relaxations plus six checks of the endpoints
and available delay, each reading two times, versus 2,048 relaxations.

All methods write every replacement. The first call needs only the ordinary
computation. `revise` uses one iterator and a batch size check, keeps the last
answer alive and uses constant bookkeeping space. A rebuild can briefly hold
both answers. Parsing a line can allocate temporary bytes proportional to the
line length. The demonstration makes one shallow copy of the initial list per
method for isolation and retains all answers for comparison. Production reuse
needs neither that copy nor an answer history.

## When to decline

If a batch has more than one replacement per eight slots, skip checking and
rebuild. This heuristic limits two-transform checks to at most a quarter of
a full pass by row count. It cannot predict the cost of individual rows.

* One call visits exactly 1,024 points in all three runs, with zero probes.
* On 64 lines the eighth of eight writes fails the proof. Both full passes
  still run, plus 16 line transformations. A dense batch of 32 comment edits
  gets zero probes and misses a reuse opportunity.
* With an exactly equal replacement the equality baseline saves the same
  build and avoids two extra line transformations.
* A single long line among 63 short ones reverses the byte comparison. The
  predicate saves a full build but raises normalization input from 32,900
  to 49,224 bytes. Output assembly still drops from 33,020 to 16,510 bytes.

For a two-call script a hit pays when the avoided second computation costs
more than admission, old-row reads, proof work and retaining the answer.
Across batches, the savings on hits must also cover failed checks on misses.
If only whole snapshots are available, finding changed slots can itself take
a full pass. Cheap direct calculations or a missing sound predicate favor
direct execution. No elapsed speedup follows from these counts alone.

## Limits and related work

Consider two parallel edges with delays `(10, 10)` or `(10, 1)`. Both yield
the same ready times. Lowering the first delay to 9 changes the answer only
in the second case. A predicate seeing only the old answer and this one
substitution must reject both. Extra information about supporting edges
could avoid that miss at a maintenance cost.

This draws on familiar ideas from incremental view maintenance, query
invalidation, change propagation, top-k thresholds and slack in scheduling.
The useful combination here is a one-write proof using the existing output
and a short batch loop with no first-call read tracking. There is no claim
of historical novelty or general acceleration of opaque programs.
