# Does guarding file bytes also help a warm search?

The [original experiment](../README.md) charged every file in full through
the first matching file. Protecting natural path order at 11/10 cut the
total charge from 23,443,775 to 22,639,562 bytes over 32 queries. In
memory, Python can stop partway through a file and visiting many small
files has its own cost. This separate experiment asks what happens to
elapsed time on those same known queries.

The [timing plan](PLAN.md) fixes the roster, cap, sample counts and
comparisons. This is a follow-up on disclosed data. The guard bounds
additive file charges only. Neither this experiment nor that bound predicts
a latency limit.

## Measured outcome

On this [recorded run](result.json), the median sweep went from 10.7068 ms in path order to 10.4856 ms with the guard. It won all 24 paired sweeps, but six of the 32 individually timed searches exceeded 1.10 times their original duration. Preparing the full guard took another 12.565 ms. At the observed difference it would require about 57 full sweeps to recover that setup cost. This estimate assumes stable costs and already available orders.

Small files first took 10.1898 ms, and joining the files with a separator once cost 78.69 µs followed by 7.4858 ms per sweep. Both totals and the single-query losses appear in the [full results](RESULTS.md).

## Run locally

Use CPython 3.10+ and the standard library. From this folder, with a local
Git repository containing the public objects at commit
`7dcd5d357cf0e5ba598617a386a899664e44ed0a`, run the following commands.

```sh
python3 -B check.py
python3 -B bench.py > result.json
python3 -B check.py --saved result.json
python3 -B report.py result.json > RESULTS.md
```

The benchmark and checks accept `--repo REPO` for a separate checkout
with the [original fixture helpers](../fixture.py), the weighted planner
and the pinned objects. Only the saved record and these scripts are
required to render the report. No checkout is changed. Git inventory
and object reads use the existing local-only fixture helper. The runner
checks every object ID, declared size, priority list and hit set before
timing. It never searches working-tree file contents.

## What runs inside each lookup

Every method accepts a text query and returns a Boolean. Each performs
strict UTF-8 encoding, preserving case and whitespace. No match locations
or query answers are cached. The source corpus lives in memory. There is
no timed disk I/O.

- Eight supplied orders, including `natural` and `small_first`, use the same
  tight loop over file references with Python's native byte containment.
- `earliest` orders files by minimum cumulative solo completion across the
  eight priorities, breaking ties by ID. `guarded` uses the deterministic
  result of [protect](../../../labs/ranked_search/weighted/guarded.py)
  with natural first and an exact cap of 11/10. These use the same loop.
- `joined` packs files in natural order once. `join_now` builds that same
  representation during every query. A byte of value FF separates each
  pair of files, giving 2,509,491 packed bytes. A valid UTF-8 pattern
  cannot contain FF, so a match cannot cross a file boundary. The
  separator is suitable for text queries. Arbitrary binary patterns
  would need a different rule.

## Reading the measurements

The primary number is the median wall time of a complete 32-query sweep
after two warm-ups. A second phase records separately timed lookups for
diagnostic comparisons. It includes clock overhead on short calls.
Each phase has 24 balanced rounds. Each method occupies each position
twice. All 32 queries remain in the set, including all six misses.

The setup phase starts with the priority ID lists. Natural and join-per-call
use the source tuple without preparation. Other supplied orders and both
derived planners create tuples of file references. Guard setup includes
the entire public solver, including its unused randomized plan. Packed
setup includes the extra byte copy. Reconstruction of the eight priority
lists from metadata is measured separately. The results do not measure
process startup, extraction or a cold file-system search.

The JSON stores per-round orders, per-method wall nanoseconds, setup costs,
source and plan hashes, integer file charges, verified hits and runtime
metadata. Each lookup vector is indexed by the original query index,
regardless of visit order. The reporter verifies the prescribed rotation,
sample shapes, charges and cap. The optional saved-record check additionally
compares the record metadata with freshly verified local source objects.
Reruns can differ with interpreter, memory layout and background load.
