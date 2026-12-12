# Exact fast-forwarding for binary tape programs

Run a deterministic read/write automaton for a specified number of transitions, or until it enters its stop state. The interpreter accepts your own rule table and signed tape seed. It returns the final state, head position, tape extent, number of ones and, optionally, every bit. [SUMMARY.md](SUMMARY.md) gives measurements and the cost of setup.

The useful cases include streaming rewrites, repeated scans of irregular data, nested counters and expanding or shrinking sweeps. An arbitrary program can defeat the shortcuts. Resource exhaustion is reported as an error.

## Try it

Use Python 3.10+ with its standard library and a GCC or Clang C++17 compiler supporting signed 128-bit integers and bit-count builtins. Set `CXX` if the compiler is not named `c++`. On macOS the build looks up the SDK with `xcrun` when `SDKROOT` is unset. No network or installation is required.

From this directory run

```sh
python3 -B tape.py 1RA0RZ --bits 001 --steps 8 --full
python3 -B check.py
python3 -B bench.py
```

The example writes ones over the first two zeros, erases the next one and moves right into Z. After three steps the head is at 3 and the tape over cells 0 through 3 is `1100`. Each command builds a temporary executable. To keep a build and run it repeatedly, use

```sh
python3 -B -c 'from pathlib import Path; from tape import build; build(Path("build"))'
python3 -B tape.py 1LB1RA_1RA1LB --steps 1000000000000 --binary build/tape-native
python3 -B bench.py --binary build/tape-native --steps 4000000 --trials 4 --batch 2
python3 -B bench.py --binary build/tape-native --horizon 1152921504606846976
```

## Program format

* A table contains 1–25 rows separated by underscores, in order A through Y. Declare only the rows you use. Each row has one action for a zero followed by one for a one. Each action consists of a write bit, a move `L` or `R`, and a declared state or `Z`. For example, `1LB1RA_1RA1LB` paints a blank cell at either end of a growing interval and turns back.
* The head starts at address 0 in A, or in the state chosen by `--start`. Characters in `--bits` occupy consecutive increasing addresses from `--offset` (default 0). Outside this seed the tape is zero in both directions. The empty seed ignores its offset.
* A step reads, writes, moves by one and changes state. The transition into Z counts, including its landing position. `--steps` is the maximum number of steps, default one million. A zero budget returns the initial configuration.
* `low` and `high` include the seed, even its zero padding, and all head positions, including the last. `--full` returns that inclusive interval from left to right. Summary mode returns `"-"` in the tape field and counts ones over the whole tape.

### Python batches

```python
from pathlib import Path
from tape import Query, build, run_many

binary = build(Path("build"))
queries = [
    Query("edit", "1RA0RZ", "001", steps=8),
    Query("seed", "1LB1RA_1RA1LB", bits="101", offset=-1, start="B", steps=127),
]
for row in run_many(binary, queries, engine="auto", width=12, output="full"):
    print(row.name, row.steps, row.state, row.head, row.tape)
```

Each call starts one native process. Each item starts on a fresh tape. Entries in the exit caches survive across items and are checked against the exact transition slots used to create them. Query names stay in Python and may repeat. The list preserves input order. Validation raises `ValueError` for bad inputs. An exhausted native budget fails the call with `RuntimeError`. Use smaller batches when requesting many full tapes since the wrapper buffers the request and response.

### Reusing results across tables

Run related tables in one batch to reuse exits whose dependencies are unchanged. Here A either preserves or complements a bit, and B is unreachable. Both schedules process the same 32 queries with fresh initial tapes. The cold order changes A every time. The warm order groups identical A rows, changing only B except at the midpoint.

```python
from pathlib import Path
from tape import Query, run_many
from workloads import cases

binary = Path("build/tape-native")
seed = next(q.bits for q in cases() if q.name == "mixed-sweep")
p0, p1, c0, c1 = [Query(a+b, a+"_"+b, seed, steps=1020)
                  for a in ("0RA1RA", "1RA0RA") for b in ("0RB1RB", "1LB0LB")]
for name, jobs in [("cold", [p0,c0,p1,c1]*8), ("warm", [p0,p1]*8 + [c0,c1]*8)]:
    rows = run_many(binary, jobs)
    print(name, *(sum(getattr(r, field) for r in rows)
                  for field in ("literal", "cached", "work", "visits")))
```

Both schedules reached 32,640 steps in 2,720 visits. The cold order executed 19,584 literal steps and used 25,024 work units. The warm order executed 1,224 literal steps and used 4,114 units. The small batches had similar elapsed times. This example measures avoided execution.

### Native line format

`tape-native ENGINE WIDTH OUTPUT WORK` reads one whitespace-separated request per line on standard input. A row is `TABLE START STEPS OFFSET BITS`. Use a dash for an empty seed and decimal integers, with an optional minus on the offset. A complete example is

```sh
printf '%s\n' '1RA0RZ A 8 0 001' | build/tape-native auto 12 full 50000000
```

Each response has 14 tab-separated fields in the following order.

```text
steps state head low high ones tape literal cached repeated cycles affine work visits
```

The native process exits with code 2 and writes the row number to standard error on a rejected row. Earlier native rows may already have been printed. The Python wrapper returns results only after the complete batch succeeds.

## What the engines do

| Engine | Method |
|---|---|
| `literal` | Native single-step loop with a byte per cell, two growable tape halves and direct transition indexing. |
| `block` | Memoize the first exit from one aligned word of width W, entered at the left or right edge. |
| `strip` | Compose those exits inside two words straddling a cut. Keep the rest of the tape in two run-length stacks and consume repeated identical words in batches. |
| `auto` | Add periodic output streams, nested local caches, whole-configuration cycles and checked affine replay of sweeps. Default. |

The clock categories `literal`, `cached`, `repeated`, `cycles` and `affine` are disjoint and sum to the actual `steps`. They count transitions executed directly, taken from a saved exit, translated along a strip or periodic stream, skipped via exact recurrence, or covered by checked affine induction, respectively. A cached parent counts once for its whole duration. `visits` counts outer dispatches. `work` charges direct transitions, cache visits at every level and attempted symbolic replay steps. It omits hashing, stack copies, validation, formatting and process setup. It bounds interpreter work in those units. Use elapsed time to compare speed.

### Why the shortcuts preserve the result

1. **First exits.** Each exit stores the input words and entry control, modified words, final head and state, elapsed time, extrema and a bit mask of the executed rules. A hit requires exact input equality, sufficient remaining time and no change to any used rule since construction. Hash collisions can evict an entry. They cannot certify a hit. Renaming, deleting or restoring a used rule invalidates old entries conservatively. A clipped interior prefix is never installed as a complete exit.
2. **Repeated words.** After a forward exit, compare the new state and trailing word to the originals. If they match, every identical next word recreates the entry translated by W. The repeat count is limited by both the front run and the remaining budget. The first and last translations give the extrema. For a periodic stream, `stream.hpp` requires an empty half-tape ahead and a complete sequence of forward exits returning to the same state and carry word. Future copies emit the same ordered words. Any residual execution is shorter than a period and cannot touch discarded history. Earlier data is retained at its original addresses for output.
3. **Nested windows.** `nested.hpp` tries a wider window after a costly pair entry recurs at the same cut. Level r holds r words on each side. At its center it uses level r−1, down to a pair. At any other interior cut a pair suffices and fits wholly inside the parent. Each child moves to a new boundary, halts or uses the remaining budget. The parent composes modified words, translated extrema and the union of rule dependencies. An inner hit leaves outer words untouched. Each window is at most 16 words per side.
4. **Cycles.** When the complete relevant configuration recurs, including position, state and tape contents within the interval, it repeats the witnessed path before it can read outside. Only whole periods are skipped. The positions visited in the first copy already cover subsequent copies.
5. **Changing sweep lengths.** `replay.hpp` compares two turn snapshots to propose a period and changes in run lengths. It replays the proposed period from the current cursor with each length represented as `base + slope*i`. Each branch must stay valid throughout the chosen range of copy indices, including run exhaustion, merging and reading zeros beyond the stacks. All exits must be available and validated. The final control and words must match, and each resulting length must equal the entry expression at `i+1` as an identity. The net cut translation must be constant. Induction then gives the state after any admitted number of copies. An arithmetic series gives the elapsed time. Binary search clips it to the budget. Absolute extrema are linear in the copy index, so their endpoints suffice. A failed proposal leaves the cursor unchanged.

The 2⁶⁰ transition ceiling bounds coordinates and aggregate clocks. For symbolic summation both the number of copies and the first and last positive durations are at most 2⁶⁰. The product before division by two fits within 2¹²¹ in signed 128-bit arithmetic.

## Tests and measurements

`check.py` compares full tapes against a separate Python interpreter using a set of occupied signed addresses. It covers all one-state action pairs on both starting bits, deterministic generated tables through 25 states, clipped exits, halt moves, nonzero seed offsets, cache invalidation, resource failures and independent analytical clocks. Long tests check closed-form endpoints without a step-by-step run of the same duration.

`bench.py` times the four compiled engines on the same batches. The fixtures in `workloads.py` include periodic and irregular scans, growing sweeps, binary increment and a terminating prefix parity transform. Before timing, every engine's short full tapes are checked against independent formulas. Every timed summary is checked after timing. Rotating the launch order balances the first position every four trials. Each trial includes process launch, serialization, simulation and result parsing. Compilation and formula evaluation are excluded. Change `--case`, `--width`, `--batch`, `--trials` or `--steps` to test a particular cost profile.

`--horizon` is a separate endpoint test for `auto` with a fresh process per case. It sets a 250,000-unit work limit. A cap means no answer was verified for that input. No wall-time ratio is inferred for an unrun baseline.

## Limits and trade-offs

* Widths 1–16 are supported. Default 12 balances cache reuse and coverage. Changing width can change cost dramatically. The interpreter never assumes a specific table or workload.
* Seeds and absolute offsets are limited to 1,000,000 cells each. Budgets are 0 through 2⁶⁰. `--work` defaults to 50,000,000 per query and accepts 1 through 1,000,000,000. An exhausted work budget gives no endpoint.
* Full output is limited to 10,000,000 cells. Each half of a literal tape holds at most 2²⁴ cells, of a block tape at most 2²² words, and of a compressed tape at most 2²⁰ runs. Summary output avoids materializing long repeated data.
* Stable patterns benefit most. Short jobs, cache misses, distinct words, or many reversals can make the extra machinery slower than the literal loop. Periodic output detection retains at most 4,096 exits. Affine proposals are restricted to 160 runs and 4,096 dispatches. These bounds limit opportunity, with ordinary simulation as the fallback.
* Every answer is a finite simulation at the requested budget or an earlier stop. Reaching a budget by itself gives no information about later behavior.
