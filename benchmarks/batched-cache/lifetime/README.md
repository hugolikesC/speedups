# Evicted answers can stay alive in a yielded list

The frozen [scratch and ordered controls](../controls.py) leave the
correct IDs in their caches. On CPython, each also keeps a reference to
the whole last output list while suspended. **After a caller drops a row
of 64 distinct results at capacity 16, the two generators still hold
references to 48 results outside the boundary cache.** Neither looks up
those answers again through the old list.

The [protocol](../PLAN.md) calls for release of excess results before
yield. A literal requirement that the implementation relinquish every
reference to an evicted answer at handoff fails for both controls. Their
logical cache membership and evaluation counts still pass. The primary
benchmark collects all output lists, so the caller in that particular
measurement already keeps these answers alive. A streaming consumer
that discards completed lists can see a different lifetime.

The [recorded observations](observations.json) include both dropping a list and clearing it before dropping it.

## Why it happens

In a loop ending with `yield out`, the generator suspends with the local
`out` bound. Dropping the caller's copy of the reference leaves the list
reachable through that local. The generator asks its source for the next
batch before replacing `out`. A slow producer can therefore prolong the
lifetime. The effect involves one row per suspended iterator. Merely
adding `del out` after the yield would still leave the reference intact
through suspension.

[release.py](release.py) keeps the scratch lookup and trimming logic
inside a normal per-list function. It returns the row, releasing its
locals as it finishes. The generator passes the row through with
`yield from map(serve, batches)`. This is a separate implementation for
comparison. The registered scratch method remains unchanged.

```python
from release import run

rows = run(str.upper, iter([["a", "b", "a"], [], ["a"]]), max_entries=1)
assert list(rows) == [["A", "B", "A"], [], ["A"]]
```

Scratch can still store more than K entries **during** a batch. This
change addresses the handoff only. Every result remains live as long as
the caller or another owner retains it.

## Measurements

The probe creates an answer bank of distinct dynamically allocated exact
`bytes`. The bank owns the same reference to each throughout the test.
We compare reference counts against that baseline, checking that the
returned objects are the original answers. The table counts how many
distinct answers have additional references beyond the bank. The small
test uses two IDs, K = 1 and 123,457 bytes per result. The wide test uses
64 IDs, K = 16 and 4,097 bytes per result.

| Method | Extra reference to row | Small after drop | Wide after drop | Wide outside last 16 | Wide after clear then drop |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct | 0 | 0 | 0 | 0 | 0 |
| functools LRU | 0 | 1 | 16 | 0 | 16 |
| Ordered | 1 | 2 | 64 | 48 | 16 |
| Scratch | 1 | 2 | 64 | 48 | 16 |
| Release | 0 | 1 | 16 | 0 | 16 |

For each method the counts after dropping the row persist through garbage
collection and into the next input pull. In a separate run, clearing the
row before dropping it removes all the extra references outside the last
K. That isolates the list's role. After a subsequent empty output all four
caching methods hold exactly the last K answers in these probes.

Exact lists and bytes do not support weak references. A complementary
test uses weak references to a callable object and its input iterator.
Every method releases both after normal exhaustion or explicit close, or
when an unfinished iterator is discarded. This holds even with an earlier
output kept by the caller.

## Verify

Run from this folder on a standard GIL-enabled CPython 3.10+ build
outside a debugger or tracing tool.

```sh
python3 -B check.py
python3 -B check.py --json
```

[check.py](check.py) separately checks values, types and the expected
call sequence for each control on 1,818 streams. It enumerates starting
orders and short words, issues probes for the expected final residents,
reuses input buffers, changes returned lists, and includes a stream with
no batches. The lifetime checks require the exact observed patterns above,
including the two retained buffers. CPython 3.10.22, 3.13.18, 3.14.8 and
3.15.3 produced identical JSON with SHA-256
`dca1024685e223a6728495a1fdc7ca40a269a51560a20fcce5894acfc1983149`
using LF line endings.

For a separate method, import [audit](audit.py) and call `audit.audit(run)`
with the three-argument interface shown above. Inspect `small_drop`,
`small_clear`, `wide_drop`, `wide_clear` and `owners`. Under each sample,
`outside` counts extra identities outside the expected last K. A false
`same_objects` makes the identity test inconclusive for copied answers.
These probes measure references to known objects, with no estimate of
allocator usage, total bytes, execution time or every possible retention
path.
