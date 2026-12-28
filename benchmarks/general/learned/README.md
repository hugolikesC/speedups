# When can a program infer its own memo key?

A booking request might consult the full roster or combine two shift masks. Changing an inactive shift can defeat a whole-record cache even though the answer stays the same. The [CL prototype](../ideas/CL/idea.md) records which integer positions the program actually reads. This experiment asks whether avoiding evaluations pays for discovering, validating and retaining those projections. The [fixed plan](PLAN.md) gives the six streams, baselines and accounting rules.

## Why conditional reuse works

A stored trace records each index and the observed values in order. Consider another fixed-width payload with equal values at all of those indices. A deterministic program starts from the same state. After any matching prefix the next observation or return is identical, so induction gives the same result. A branch selector is itself an observation. If it changes, the old projection fails validation. The lookup uses value equality even when integer hashes collide. A missing projection, an oversized trace or a paused cache can lose reuse while preserving the answer.

This depends on stable, immutable inputs and program configuration. The entry point can observe the payload only by valid integer subscripts. Reading global time or mutable state, testing object identity or allowing a row to escape would invalidate this argument. Recreate the program when the catalog changes. Never cache the final event ID inside a step whose key omits it.

## Reproduce

Use the standard library and regular GIL CPython. Run in this directory. The small tests work on Python 3.10 or newer, with synthetic clock readings only.

~~~sh
python3 -I -B -S -bb check.py
PYTHONHASHSEED=349001 python3.13 -B -S trial.py --measure --out py313.json
PYTHONHASHSEED=349001 python3.15 -B -S trial.py --measure --out py315.json
python3 -I -B -S trial.py --verify py313.json py315.json
python3 -I -B -S trial.py --replay py313.json py315.json
python3 -I -B -S tables.py > RESULTS.md
~~~

Recordings require fresh paths. Keep published results intact by using a separate copy of this directory tree when rerunning. The driver checks the exact CL source and records hashes of the local programs, plan, data and expected answers. Verification regenerates the streams, independent answers, call counts, cache counters and schedules. Replay also runs each plain method without clocks. The tables require matching input and work records on both runtimes. Timings and traced allocation values have structural checks. The recording digest detects edits but cannot authenticate execution.

## Reading the comparison

- Compare CL to **Direct** to check if reuse paid at all. Compare to **Payload** to check if learning keys adds value beyond a short standard-library wrapper.
- **Hand** is a practical alternative when the programmer can move caching to the numerical operation. It pays for selecting arguments on every request, uses one C-backed 64-entry LRU and can share identical arguments across branches.
- The dispatch streams use the same on-demand heap search in all methods. An application with a long-lived static graph could instead precompute route costs. The reference does that solely to verify the answers. The experiment similarly leaves specialized signal indexing and full-image filtering outside its scope.
- Few distinct selected keys are insufficient on their own. Three alternating paths can repeatedly evict complete CL tables. A repeated nine-field request exceeds the admission rule. The exact probe, store, eviction and bypass counters help explain both effects.
- Every row is already parsed. Setup covers program binding and new caches. No data ingress, remote service, process launch or preparation of the immutable catalog is measured. Memory observations are extra Python allocations above that preloaded input. Reused answers can also share storage.

All tests are synthetic. The important comparison is the full cost at this workload and capacity, including losses. Reduced callback counts alone do not establish faster execution.
