# Reverse dependencies for changing data

`candidate.run(evaluate, initial, frames)` yields one fresh list for each
`(delta, requests)` pair. The caller supplies a stable initial dictionary and
a complete stream of edits. Keys and request IDs are strings. Values are
strings, bytes or integers. A delta value of `None` deletes the key. Each
read returns its current value or `None` for a missing key.

```python
from candidate import run

def price(item, read):
    region = read(item)
    return read(region) if region is not None else None

initial = {"lamp": "east", "east": 16, "west": 16}
frames = iter([({}, ["lamp"]), ({"lamp": "west"}, ["lamp"]),
               ({"west": 18}, ["lamp", "lamp"])])
assert list(run(price, initial, frames)) == [[16], [16], [18, 18]]
```

Each cached calculation gets one shared, single-use invalidation ticket. A
read subscribes it to the key, even when the key is absent. Repeated reads
overwrite the same subscription. Changing a key empties each live ticket
and removes its cached answer. Other subscriptions to that ticket become
inert immediately. Recalculation waits until the ID is requested. In the
example, switching regions replaces the dependencies even though both
regions initially charge 16.

This is safe for deterministic, side-effect-free calculations that depend
only on the request and current reads. If every previously observed answer
is unchanged, the next read or return is unchanged at each step. A change
to an unobserved key cannot redirect that execution. Evaluators must be
total and return an integer, byte string, string, Boolean or `None`.

## Costs and limits

* For larger batches with many distinct IDs, a pilot can compare eight
  tracked positions with eight direct positions. Repeated demand favors
  caching. Heavy turnover can switch execution back to direct evaluation.
  These decisions affect work and timing only.
* An edit visits the subscription lists for changed keys. Changes arriving
  with empty request lists are combined until the next request.
* For a repeated request sequence, sparse changes can patch unique positions
  in a private result list. Duplicate IDs use the general lookup path after
  invalidation. Producing a fresh list still takes linear time in its length.
* Large initial maps are read lazily. Memory can grow with distinct reads,
  edits, deletion markers, cached IDs and subscription pairs. Periodic sweeps
  remove stale links and trim large answer sets. There is no fixed byte cap.
* Many affected requests, cheap calculations or little reuse can make direct
  evaluation faster. The cost of discovering edits is outside this interface.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
734 generated frames against direct execution, including changing branches,
deletions, exact output types, repeated reads, interleaved streams and reused
input buffers. A separate six-frame example has 16 requested positions.
Evaluating each distinct ID once per frame needs 11 calls. The incremental
method uses four. These counts measure skipped calls, with no timing claim.
