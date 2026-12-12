# Where batch memory goes

When every output position needs an answer, a short cache can leave many
equal objects in the caller's list. With 16 slots and 17 IDs in rotation,
one batch of 2,048 requests peaked at 4,283,793 traced bytes with
`functools.lru_cache` and 58,193 bytes with a temporary dictionary. Both
retained exactly 33,296 bytes of answers after the caller dropped the list.
With all IDs distinct the temporary dictionary increased peak memory.

## Reproduce

Run in this directory with CPython 3.10 or newer and the standard library.

```sh
PYTHONHASHSEED=280173 python3 -B check.py
PYTHONHASHSEED=280173 python3 -B bench.py > rerun.csv
PYTHONHASHSEED=280173 python3 -B check.py rerun.csv
```

The [72 recorded rows](results.csv) cover 24 synthetic setups on CPython
3.15.3, macOS arm64. Two runs produced identical CSV files. This study
measures allocations and calls, with no elapsed time claims.

## Three policies

[The two strict controls](candidate.py) are `builtin` with
`functools.lru_cache` and `ordered` with an `OrderedDict`. Both admit every
miss, process requests in order and keep up to K cached answers without
looking back into the output list.

The batch-scratch reference `run(evaluate, batches, max_entries)` copies the
incoming ordered cache into a temporary dictionary. It processes the exact
same LRU transitions as `ordered`. On a miss, it can reuse an answer the
batch has already evicted. If the temporary dictionary also misses, it calls
the evaluator and remembers the answer. Deterministic immutable answers make
these substitutions safe. Each resident hit moves the same ID to the end.
Each resident miss admits the new ID and, if full, evicts the same oldest ID.
The policies therefore agree on LRU order after every step. The temporary
dictionary goes away before the caller receives the result.

## Peak bytes for cold batches

Each call builds a fresh 2,048-byte label. N requests cycle through D IDs.
Every row begins with an empty cache.

| K | N | D | builtin | ordered | scratch |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 64 | 32 | 137,425 | 136,577 | 72,016 |
| 16 | 512 | 32 | 1,073,361 | 1,072,513 | 75,760 |
| 16 | 2,048 | 32 | 4,283,793 | 4,282,945 | 89,776 |
| 64 | 2,048 | 32 | 89,352 | 88,088 | 89,488 |
| 16 | 2,048 | 16 | 54,792 | 53,656 | 54,688 |
| 16 | 2,048 | 17 | 4,283,793 | 4,282,945 | 58,193 |
| 16 | 2,048 | 2,048 | 4,283,793 | 4,282,945 | 4,335,481 |

With 17 IDs and 16 slots, strict LRU misses 2,048 times. The output alone
keeps 2,032 evicted objects alive. Scratch evaluates 17 times and the output
alone keeps one evicted object. At 2,081 bytes per object this accounts for
4,228,592 and 2,081 bytes respectively. Both output lists use 18,232 bytes
for the list itself.

After dropping that output, the suspended iterators and caches held 36,384
bytes for builtin, 35,928 for ordered and 35,984 for scratch. The matching
`None` runs held 3,088, 2,632 and 2,688 bytes. Each difference is exactly
16 answer objects. All traces reached zero after iterator release.

With 2,048 distinct IDs all three policies make 2,048 calls. The extra
dictionary occupies 51,968 bytes just before release. Returning `None`
instead of labels makes this overhead conspicuous. Peak bytes are 22,632
for builtin, 21,784 for ordered and 92,576 for scratch.

## Separating the costs

* Each ID uses one prebuilt string. Inputs and their iterator predate
  `tracemalloc`. An empty warm-up initializes function metadata.
  Measured runs use fresh caches. A primed run first
  fills K slots with unrelated IDs, discards the first output and resets
  the peak while retaining the cache. Counts refer to the measured batch.
* The `none` and `bytes` columns use paired allocation traces. Peak includes
  temporary allocations. Current bytes are sampled after collection at yield,
  after dropping the output while suspended, and after iterator exhaustion.
  Subtracting the two drop samples isolates cached answer objects. The
  difference at yield also includes answers held only by the returned list.
* A separate replay measures the shallow temporary dictionary and counts
  answers reachable only through it just before release. The table can hold
  K + D IDs. With 64 primed slots and 65 new IDs, scratch alone still holds
  133,184 bytes of evicted answers at that instant. Peak minus live bytes
  cannot isolate this cost because several allocations may peak at different
  times.
* The checker verifies calls, mutated and reused lists, eviction order,
  retained IDs and the byte accounting. Counts of traced allocations exclude
  prebuilt ID storage. Process resident memory and allocator overhead may
  differ.
