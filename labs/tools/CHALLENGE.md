# Can a recurring workflow skip repeated argument work?

Run `python3 -B challenge.py` here with Python 3.10 or newer. The script contains a reusable single-worker plan and an independent invoice calculation. All handlers are local. These are measured wall times with no simulated waits.

Two price changes each precede 64 quotes and 64 tax calculations. The handlers see fresh prices on every run. In the dense case a tax calculation requires all quotes to succeed. In the sparse case it requires just its own quote. With eight products, 34 physical calls produce 258 ordered results. With 64 products every call is distinct.

## What won

Medians in milliseconds on CPython 3.15.3 over five shuffled rounds. Setup covers compilation. Cold includes setup and one execution. Warm runs the prepared plan once. The last column times five consecutive batches including preparation, with a different revision in every phase. Stock rebuilds every time. The timed region starts with existing jobs and registered operations and ends with ordered results. Checks run separately.

| Products and dependencies | Method | Setup | Cold | Warm | Five batches |
|---|---|---:|---:|---:|---:|
| 8 dense | Stock | — | 4.886 | — | 25.169 |
| | Direct | 0.024 | 0.114 | 0.089 | 0.531 |
| | Exact | 4.096 | 4.454 | 0.553 | 7.457 |
| | Symbolic | 3.979 | 4.810 | 0.289 | 5.507 |
| 8 sparse | Stock | — | 2.095 | — | 11.525 |
| | Direct | 0.022 | 0.115 | 0.090 | 0.529 |
| | Exact | 1.548 | 2.070 | 0.569 | 4.440 |
| | Symbolic | 1.630 | 1.895 | 0.291 | 3.273 |
| 64 sparse | Stock | — | 2.944 | — | 12.861 |
| | Direct | 0.025 | 0.166 | 0.145 | 0.788 |
| | Exact | 1.568 | 2.576 | 0.975 | 6.603 |
| | Symbolic | 1.702 | 2.660 | 0.991 | 6.891 |

For five dense batches the symbolic plan was **4.57×** as fast as stock dispatch and **1.35×** as fast as the optimized exact plan. Warm execution alone improved 1.91× over exact. The corresponding sparse gains were 3.52×, 1.36× and 1.96×. With unique products the exact plan won over symbolic. The fastest method throughout was a direct dictionary loop using the same callbacks. It assumes this layout, known successful operations, integer keys and fixed result shapes. It skips general graph validation and error handling.

## Why the shortcut works

`run = compile_serial(jobs, registry)` validates and snapshots once using local dispatcher internals. Call `run()` for each fresh batch. Rebuild when jobs, arguments, bindings, handlers, scope or priority policy change. The one-worker frontier releases children on completion even for skips and errors. Its order can therefore be computed once. The exact variant (`symbolic=False`) still resolves and encodes every eligible bound request.

The symbolic variant groups reusable jobs by barrier interval, operation and static inputs, then by the ordered binding fields, source groups and paths. Nonreusable jobs have distinct identities. Each replay checks a job's own prerequisites first. By induction, successful sources in the same group give identical copied values. A previous resolution in the group proves the same paths work and the arguments match. Skips never establish this fact. On a miss the full key still catches equal inputs from different paths. Every replay starts with fresh outcomes. The checks cover ordered values, physical call traces, isolated results, failed prerequisites, missing paths and a blocked write.

## Even high duplication can lose

For 32 cheap lookups on four products, a shared prebuilt integer mask costs almost nothing to test for truth. Exact reuse serializes the whole integer for every job. A one-byte mask took 0.201 ms plain and 0.222 ms with reuse. At 16,384 bytes the times were 0.200 and 0.891 ms despite saving 28 calls. On CPython, this key work grows with mask length while the unkeyed handler's work stays constant. Measure the key cost as well as the hit rate.

## Cross-check of the simulated waits

Running `python3 -B bench.py --case hot --repeat 5 --workers 4` and then adding `--asyncio` reproduced the original pattern. Priority dispatch took 8.223 ms versus 99.943 ms for the pool and 7.852 ms for the keyed pool. The coroutine times were 6.894 ms versus 86.208 ms for bounded gather and 6.237 ms for keyed gather. Most of this gain comes from avoiding 76 simulated waits.
