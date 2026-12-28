# Shared short-circuit evaluation

Many consumers apply different conjunctions to the same sequence of records.
One observed failure can rule out every consumer that needs that check.
A later check can be skipped entirely when it has no surviving users.

## Input and answer

`direct`, `strong` and `optimized` each take one immutable
`(kind, checks, rules, records)` tuple. A rule is a tuple of zero-based
indices into the checks. The answer is a tuple of byte strings in record
order. Each byte corresponds to one rule in the supplied order, with value
1 for a match and 0 otherwise. Empty rules match and duplicate rules keep
their own positions.

| Kind | Record | One passing check |
|---|---|---|
| `search` | Report in bytes | A required byte phrase occurs anywhere |
| `kits` | Tuple of nonnegative inventory counts | A pair `(part, n)` requires at least n units at that index |
| `calendar` | Sorted tuple of appointment times | No appointment starts in the half-open window `[a, b)` |

Kit requirements are lower bounds on one inventory snapshot. Checking a
rule consumes no inventory. Calendar entries are point commitments. Each
rule checks all its windows against the same appointments.

`cases(seed)` generates 64 rules per job. Reports arrive in runs from the
same workshop bay. Chassis availability persists over four successive
inventory snapshots. Itineraries share long workshops and shorter sessions.
The adverse inventory has just three snapshots with a chassis shortage.

```python
from trial import optimized

rules = ((0,), (0, 1), (1,), ())
job = ("search", (b"bay 03", b"open"), rules,
       (b"bay 03 door open", b"bay 02 door open", b"all quiet"))
assert optimized(job) == (bytes([1, 1, 1, 1]), bytes([0, 0, 1, 1]),
                          bytes([0, 0, 0, 1]))
```

## Evaluation

Direct scans each rule until its first failure. Strong compiles rule sets,
tests each used condition once per record and checks for disjointness with
the failed set. Its setup takes expected linear time in the rules and
their entries. When everything passes it can reuse a complete answer row.

The shared evaluator builds the inverse relation from each check to its
users. Each user's flag is the low bit of one byte in a Python integer.
An intersection identifies the surviving users of a check. A failure
clears just those bits. If all bits clear, evaluation stops. Otherwise
each final bit is set exactly when all checks for that user passed.
Little-endian conversion emits a complete ordered answer row.

Start with the most widely used checks. Move each effective failure to
the next front position by swapping with a visited entry. No unseen
condition moves, and the next record starts with the full live mask.
Only the ordering persists between records. This requires pure, total
checks whose evaluation order is unobservable. An API exposing the first
failed check would need different handling. No state persists between jobs.

For C checks, R rules, E incidences and W machine words per R-byte integer,
setup costs O(C + (R + E + C) W + C log(C + 1)) including mask population,
counting bits and sorting by fan-out. Working space is O(CW + R) beyond
the input and output assembly, which holds a row reference per record.
Each record visits at most C entries, with O(W)
mask work per visit plus the tests actually run and O(R) output. Search
uses byte containment, inventory uses an indexed comparison and calendar
checks use binary search. Jobs with fewer than three records or four rules
use direct evaluation. The same choice applies to all kinds.

Most savings require early failures shared across rules. A condition
required by many rules may always pass. Moving it ahead of cheaper local
failures can add work. When almost all checks pass, the index and wide
integer operations add overhead. The fourth job stresses that case.

## Replay

Run `python3 -B check.py` here with Python 3.10 or newer. The check compares
both seeds and additional small cases with an independent oracle, including
empty inputs, repeated users, boundary times and changing failure order.
It reports logical condition evaluations separately from setup and output.
These counts alone do not predict elapsed time.
