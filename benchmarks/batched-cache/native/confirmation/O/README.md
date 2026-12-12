# Memory around one wide batch

This supplemental probe compares three `functools.lru_cache` policies with
the supplied native `chain.run`. It reports traced Python allocations in bytes
and evaluator calls. It performs no timing.

## Reproduce

Run `python3 -B check.py` in this directory with CPython 3.10 or newer.
This dry run uses a Python stand-in with tracing disabled. It checks answers,
call order, capacity calculations, failure handling and JSON serialization.

For the actual comparison, make the matching native extension and its
`chain` wrapper importable first. Use a quiet process without an active trace.

```sh
PYTHONHASHSEED=280173 python3 -B - <<'PY'
import json
from chain import run
from probe import measure

print(json.dumps(measure(run), indent=2, allow_nan=False))
PY
```

## Inputs and capacities

Each synthetic stream has 25 lists of 16 requests unless specified below.

* `hot` cycles through eight IDs. `turnover` uses 400 distinct IDs.
* Both wide streams cycle through 64 IDs in ordinary lists. List 13 is
  replaced with 1,024 requests for a separate set of IDs. `wide-repeat`
  cycles through 32 and `wide-unique` uses 1,024 distinct IDs.

Chain keeps K slots between lists, with K set to 16 or 64. The built-in
controls use K, P or no limit. P is the largest union of the incoming
K-slot LRU keys and a list's IDs. It is given to `lru_p` from the start,
even when smaller than K. Equal slot counts allow different byte costs.

## Reading the report

Each run starts cold. Inputs and reference answers predate tracing. Every
output is checked. A separate replay verifies the evaluation sequence.
The `none` callback shares one singleton. The `bytes` callback creates a
fresh 1,024-byte label per call, so equal answers can occupy separate space.

* `collect_peak_B` includes cache construction and all ordered output lists.
  `outputs_live_B` samples after exhaustion with those lists still held.
* A separate run discards each output immediately after checking it.
  `drop_peak_B` takes the highest delivery or exhaustion peak, resetting
  after each check. `suspended_B` samples after lists 12, 13 and 25 with
  the iterator still live. `modeled_entries` gives the expected counts then.
  `released_B` follows iterator release.

Live samples follow full garbage collection. The trace excludes prebuilt
strings and native memory outside Python's traced allocators. These figures
cannot bound process resident memory.
