# Audit a batched-cache measurement record

Use Python 3.10 or newer with the standard library. Run the self-tests, then check a saved JSON record.

```sh
python3 -B check.py
python3 -B audit.py record.json
```

To check a decoded record, call `verify`. It returns `True` on success and raises `ValueError` with the failing field or case on error. It leaves the input unchanged.

```python
from audit import verify

names = ["direct", "lru"]
case = {
    "name": "example", "frames": 2, "outputs": 5,
    "work": {"direct": [5, 1], "lru": [1, 1]},
    "rounds": [
        {"order": order, "ns": {"direct": 90, "lru": 50}}
        for order in [names, names[::-1], names[::-1], names]
    ],
}
verify({"methods": names, "cases": [case]})
```

## What passes

- Method names and case names are nonblank strings, unique within their lists. Both controls are required. The cases list is nonempty.
- Each case has a positive frame count and a nonnegative output count. Empty request lists are allowed. Counts and nanosecond durations are plain integers, excluding booleans.
- Every work pair records calls and the count of distinct IDs called over one cold stream. All methods must call the same number of distinct IDs, at least once each. This count is zero exactly for zero outputs. With one ID, even a one-slot LRU needs only one call.
- Each other method must satisfy `calls <= lru calls <= direct calls == outputs` separately in each case. These totals are for one run.
- For `m` methods, save only the `2m` measured rounds after two warmups. Every order is a permutation with one positive time per method. Each method occupies every position twice. Each directed pair of different methods occurs as immediate neighbors twice. Round boundaries do not count. Complete orders may repeat.

## Limits

The audit checks internal consistency without loading any workload or implementation. Counts cannot identify which IDs were called or prove the outputs correct. Balanced rows cannot establish the original seed, execution of warmups or authenticity of timings. Explicit `warmup` and `timed` flags, if present, must describe measured rows. The command-line reader rejects repeated JSON keys before decoding could discard evidence of them.

The tests compare all 467 order multisets for two and three methods with an independent counting rule. Four-method and three-method counterexamples isolate position and directed-neighbor failures. Other corruptions include wrong per-case counts that cancel when pooled.
