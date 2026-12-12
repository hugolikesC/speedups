# How many evaluations can a bounded cache save?

**For one latest result per ID, the offline optimum is an interval scheduling problem.** Link consecutive requests for an ID if their complete read histories match. Keeping one link saves one evaluation. With optional admission and `K` slots, choose the largest subset with at most `K` links covering any gap. For `n` positions and `m` selected links, the exact minimum is `n - m` calls.

The [read-only evaluator contract](../../PLAN.md) supplies the inputs. This model charges one slot for a result and its read certificate, regardless of size. The cache starts empty. Eviction is free. Only a requested result can be inserted. Input state, the required output and the offline retention instructions are separate from the cache. An evicted answer cannot be retrieved from old output lists.

This is an offline reference for call counts. Learning the histories requires a complete direct pass, and choosing what to keep requires future information. The minimum excludes this pass. It gives no prediction of elapsed time. A different amount of scratch space, a different request order or a different reuse rule can change the answer. Replay uses the computed advice to produce each output list before consuming the next frame.

## Use

The module [offline.py](offline.py) needs Python 3.10+ and the standard library. Each frame contains the complete edits followed by an ordered list of IDs. A value of `None` deletes the key. A lookup returns `None` for a missing key. All edits take effect before the frame's requests.

```python
from offline import minimum, replay, schedule, trace

def evaluate(q, read):
    route = read("route/" + q)
    return read(route) if type(route) is str else None

initial = {"route/Q": "red", "red": 10, "blue": 20}
frames = [
    ({}, ["Q"]),
    ({"route/Q": "blue"}, ["Q"]),
    ({"route/Q": "red"}, ["Q"]),
    ({"route/Q": "blue"}, ["Q"]),
]
pages = trace(evaluate, initial, iter(frames))
assert [minimum(pages, k) for k in range(3)] == [4, 4, 4]
plan = schedule(pages, 2, policy="multi")
assert plan == ((0, 2), (1, 3))
assert list(replay(evaluate, initial, iter(frames), plan)) == [[10], [20], [10], [20]]
```

The four calls above alternate between two read histories for the same ID. A pair `(i, j)` means keep the result available at position `i` through its use at position `j`. Indices start at zero. A hit may start the next link. Replay uses a fresh iterator over the same data, checks each scheduled hit and yields a new list per frame.

| Policy with bypass | 0 slots | 1 slot | 2 slots | Storage rule |
| --- | ---: | ---: | ---: | --- |
| `latest` | 4 | 4 | 4 | Each ID can retain only its most recently requested version. |
| `retained` | 4 | 3 | 3 | An uncached miss may leave an older version of that ID in its single slot. |
| `multi` | 4 | 3 | 2 | Different versions of an ID may occupy separate slots. |

## Choices that affect the minimum

* **Bypass** defaults to `True`. A miss can be answered without acquiring a slot. With one slot and requests A, B, A, bypassing B costs two evaluations. With `bypass=False`, service must occupy a slot even on a miss. B displaces A and all three calls are needed. A nonempty trace then requires at least one slot.
* **Restoration** is allowed by default. Suppose a request reads a missing key. An intervening frame inserts it, another removes it, and the same ID is requested only after removal. If its other reads are unchanged, the first certificate is valid again. Setting `eager=True` in both `trace` and `replay` makes effective edits permanently invalidate old reads, including edits in frames with no requests. No-op edits leave revisions unchanged.
* **Frame scratch** changes where capacity applies. The default counts every ordered position, including duplicates. `frame_minimum(pages, lengths, slots)` models latest versions with free scratch within a frame and a limit between frames. Supply one request count per frame, including zeros. For frames [A], [B, A], [B] with unchanged histories and one slot, the fixed order costs three evaluations. The frame variant can use A before admitting B and costs two.

See [the proof](PROOF.md) for the exact constraints, exchange argument and scope. The latest and multi-version scheduling sweeps take `O(n log(K + 2))` time after forming links. The optional retained-version solver can take exponential time and is intended for small instances.

## Verify

```sh
python3 -B check.py
python3 -B check.py --length 7
```

The [checker](check.py) compares 29,424 schedules and 400 frame minima with independent exhaustive cache-state searches by default. The longer command covers 459,504 schedules, including every word through length seven over four ID and history pairs. Checks include dynamic branches, repeated and absent reads, changes in type, duplicate requests, zero-read requests, empty frames, exact output types, call counts and forward-only replay.
