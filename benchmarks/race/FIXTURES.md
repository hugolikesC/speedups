# Cooperative race fixtures

Three ordinary queries have pairs of exact algorithms whose relative
cost reverses across inputs. Eight deterministic cases include two
controls where neither generator has a meaningful lead. Everything
runs with the Python standard library and locally generated data.

## Interface

`fixtures.cases()` yields `(name, direct, factories)`. The direct control
takes no arguments and returns an ordinary integer or boolean. Each value
in the ordered `factories` dictionary is a zero-argument callable returning
a fresh Python generator. Each `next()` yields `None` or finishes with the
answer in `StopIteration.value`. A generator can finish on its first call.
The inputs are immutable. There are no result caches, persistent search
states or dependencies on any scheduler.

```python
from fixtures import cases

name, direct, factories = next(cases())
answer = direct()
for label, factory in factories.items():
    stream = factory()
    while True:
        try:
            payload = next(stream)
            assert payload is None
        except StopIteration as done:
            assert done.value == answer
            print(name, label, done.value)
            break
```

Recreating or comparing algorithms should use fresh generators. Build
the case before starting the per-query timer. The graph and both adjacency
lists, sorted ID inputs, and binary log are the supplied inputs to every
corresponding procedure. The case generator performs no query evaluation.

## Queries and work units

**Minimum-hop routing.** Two directed trees represent an outbound
distribution network and an inbound collection network. Two transfer
paths of different lengths join distinct leaves. The queries have depth
pairs of 14 and 7, 7 and 14, or 11 and 11. Ordinary breadth-first search
from the origin and the same search from the destination along reversed
arcs return the same distance. Unreachable destinations give −1. A block
removes at most 64 vertices from a queue. In these cases each vertex has
at most two neighbors in either direction. The direct baseline performs
bidirectional BFS, expanding the smaller complete layer. Its first
intersection is optimal because the two previously reached balls were
disjoint. Both adjacency directions are assumed available. If reverse
edges must be built for a one-off query, their cost needs separate timing.

**Matching sorted IDs.** Count the intersection of two strictly increasing
integer sequences. Two inventory snapshots share most of their IDs. A
different query looks up a short manifest across a much larger inventory.
The merge drops the smaller current ID or counts a tie once. The probe
method uses `bisect_left` in the larger sequence and discards the already
consumed prefix. Both methods have a 512-comparison block budget for
comparisons between IDs. Merge handles at most 256 pairs. Probe allows
one equality test and at most `length.bit_length()` bisection comparisons
per item. The direct baseline creates a fresh hash set from the smaller
input and counts its intersection with the other. That baseline trades
extra memory for native set operations.

**Marker membership.** Find out whether a complete `status=503` token
exists in a 2 MiB uncompressed request log with 32,768 distinct sequence
numbers. The marker occurs about 64 KiB from one end, or nowhere.
Each generator assigns at most 16,384 possible token starts to a block,
then uses `bytes.find` or `bytes.rfind` without copying the input. Each
search includes the next nine bytes so that a ten-byte marker crossing
the window edge is found. The direct baseline uses native byte-string
containment over the whole log.

These budgets count application operations. Python allocation, occasional
hash-table growth, cleanup, interpreter overhead and the cost of calls
into native code affect elapsed time. The work units carry no fixed
wall-clock guarantee. Even within one task a bisection comparison in C
can cost less than a comparison in a Python loop.

## Validation and representative measurements

```sh
python3 -B check.py --repeat 1
python3 -B check.py
python3 -B check.py --json > local-sample.json
```

`check.py` checks directed graphs with an independent reachability
calculation, compares sorted intersections with explicit membership,
and tests empty, binary, repeated and cross-boundary markers. It
consumes each generator to completion and checks both the value and
the answer type. The timer includes generator creation, all resumptions
and the terminal return. Direct calls have a small wrapper to return
the same measurement shape. Each method gets one untimed warm-up and
seven shuffled timed trials by default.

The [saved sample](sample.json) is a run on an arm64 Mac. Times are
median microseconds for isolated calls. Each generator column gives
the number of `next()` calls including the final return, followed by
the time. The first and second generators follow dictionary order.

Case | Answer | Direct µs | First calls / µs | Second calls / µs
---|---:|---:|---:|---:
route-distribute | 22 | 43.9 | forward 513 / 3212.0 | reverse 5 / 27.8
route-collect | 22 | 66.5 | forward 5 / 31.0 | reverse 513 / 3374.1
route-balanced | 23 | 495.1 | forward 65 / 356.6 | reverse 65 / 355.5
ids-snapshots | 58999 | 3875.5 | merge 256 / 3575.0 | probe 2,057 / 11566.6
ids-manifest | 209 | 1027.8 | merge 257 / 2538.2 | probe 10 / 63.6
log-early | True | 36.9 | forward 5 / 35.7 | backward 124 / 1104.9
log-late | True | 1032.8 | forward 124 / 1099.1 | backward 5 / 35.9
log-none | False | 1057.2 | forward 128 / 1133.0 | backward 128 / 1131.3

The asymmetric routes and early or late markers favor opposite search
directions. Snapshot IDs favor merge and the small manifest favors
probing. For balanced routing or a missing marker, running two candidates
can duplicate most of the work. These measurements establish the cost
of the individual alternatives. A scheduler must be timed separately,
including the work spent on unfinished candidates and cancellation.
