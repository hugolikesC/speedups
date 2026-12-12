# Independent checks for cache measurements

Run with Python 3.10 or newer and its standard library.

```sh
python3 -B check.py
python3 -B audit.py record.json
```

`verify(data)` returns `True` or raises `ValueError`. When starting from JSON, use `verify(loads(raw))` from `audit.py`. The reader rejects repeated object keys, which cannot be detected after ordinary decoding.

The four stages are `apps-16`, `apps-64`, `familiar-16` and `familiar-64`. Each record lists `direct`, `lru`, `larger`, `unlimited` and `chain` in that order. Case names must be unique. Each case has ten measured permutations excluding both warmups. Every method occurs twice per position and every directed pair occurs twice as immediate neighbors within rounds. Each duration is a positive integer in nanoseconds.

## Work checks

Each method reports calls and distinct IDs for one cold stream. Distinct counts agree. The required call counts satisfy

```text
distinct = unlimited <= larger <= chain <= lru <= direct = outputs
```

At each list boundary, the ordinary LRU keys are the most recent entries in the larger cache. The larger cache has room for their union with the current list. Older entries are evicted first. For each distinct ID in the list absent from the incoming ordinary cache, chain calls once, the larger cache calls at most once and ordinary LRU calls at least once.

Let K be the stage capacity, P the peak union size and D the distinct count. Then 1 ≤ P ≤ D. When P ≤ K, all IDs fit the ordinary cache. When P = D, they fit the larger cache. Chain calls equal the final retained count plus all entries trimmed at list boundaries. This gives a ceiling of `min(K, D) + frames * max(0, P - K)`.

The tests use synthetic recency histories and invented integer durations. They include isolated failures of each balance condition. The audit checks internal consistency. It cannot recover discarded warmups, authenticate timings, verify source digests or replay answers from these counts.
