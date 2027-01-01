# Reusing interval results at verified boundaries

Pass the reference class and the interval constructor arguments to
`candidate.make(base, items, scan, join, identity, width=128, states=1)`.
The returned object supports `query`, `repeat`, `replace` and `clear`. It uses
the supplied callbacks directly. It assumes valid calls, pure scans that
compose across every split at the original offsets, and an associative
ordered join with a two-sided identity. Mutable inputs and reentry are
outside the contract.

## When work can be skipped

* The first nonempty range uses one scan. Exact replies survive until an edit,
  eviction or clear. For a growing range the new left piece must reach the
  saved entry state before the old interior can be reused. Otherwise the
  rest is scanned again. Compatible growth can read each position once.
* A long range spans at least two block widths. Revisiting the last such
  miss after sparse edits activates a local index. With one state,
  it folds blocks in a balanced tree. If a changed child produces the same
  immutable object at its parent, propagation stops on that path. Changed
  children stay current in case a later edit exposes them. With several
  states, only paths to touched blocks split. Each untouched span can
  supply a saved result for the exact incoming state. The outgoing state
  is always taken from the current right child, even on a reused join.
  Touching half the blocks retires the index.
* Overlapping long misses or a full array's worth of previous long misses
  can activate a separate index until the next edit. The highest differing
  bit of the endpoint block numbers gives a common cut. Two cached sides
  need one ordered join. For one state, a lazy disjoint sparse table grows
  outward from the cut, keeping partial edges separate. Stateful sides
  are scanned on demand and keyed by entry state.
* Repeating one position follows a deterministic state graph. Paths that
  meet can share the remaining path and cycle. All rotations use one
  boundary, so the answer consists of a stem, an optional suffix, whole
  turns and a prefix. Powers of the same turn compose by adding exponents.
  If squaring returns the identical object, every higher square is that
  object too. One copy suffices for the high bits. Lower bits still count.

Construction retains the tuple. The first changed item costs a list copy.
For B blocks, the edited tree uses O(B) slots and the static table can
use O(B log(B+1)). The latter caches up to 1,024 exact sides. The recent
table holds 256 range replies and each stateful node caches up to eight
states. Up to 128 positions each retain up to 256 repetition replies
and O(S) graph storage for S states,
including up to 63 squares and 240 four-bit products per reached cycle.
A cold repetition of length n costs O(min(S,n) + log(n+1)) operations.
An interior fragment can still take O(S). Counts assume compact results.

## Reproduce

Run with Python 3.10+ and the trusted reference file.

```sh
python3 -B check.py /path/to/interval.py
```

The check compares 3,429 replies per engine with whole scans or an
independent dense transition table, then rechecks saved replies. It
includes unhashable values, noncommuting affine maps, duplicate edits,
all 27 three-state transition maps and counts through 2⁶³−1.

| Scenario | Reference positions / scans / joins | Candidate positions / scans / joins |
| --- | --- | --- |
| Edits under an unchanged winner | 2240 / 77 / 135 | 2240 / 77 / 75 |
| Overlapping endpoints | 6484 / 369 / 1687 | 4284 / 151 / 268 |
| Growing stateful window | 1216 / 133 / 262 | 192 / 129 / 128 |
| 31 starts on one cycle | 31 / 31 / 2882 | 31 / 31 / 794 |
| Alternating first-block changes | 832 / 73 / 102 | 832 / 21 / 50 |
| Dispersed edits | 1144 / 80 / 153 | 2048 / 64 / 96 |

Positions count all items sent to scans, including setup. Dispersed edits
repeatedly split fresh spans and read more items. Short jobs, low reuse
or callbacks that allocate a fresh result on every join can also defeat
the approach. These counts omit slicing, indexing, allocation, eviction
and callback cost. They establish no runtime advantage.
