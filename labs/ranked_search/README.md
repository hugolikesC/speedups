# Search once across competing block orders

For blocks with different known costs, see the [exact weighted solver](weighted/WEIGHTED.md) and [32 file searches](../../benchmarks/weighted-search/README.md).

Three different signals point to likely errors in a large input. Which signal should get the first look? A wrong guess can force a full scan. Running the searches independently repeats work where their choices overlap.

This scheduler merges any number of priorities for one exact existence query. It assigns each block at most once and covers them all on a miss. The blocks can all contain different data. The only information reused across queries is a traversal plan. This generalizes the two-ended coverage idea in `shared_search` to arbitrary orders, including incomplete and overlapping recommendations.

## Try it

Use Python 3.10 or later with the standard library. In this directory run

```sh
python3 -B check.py
python3 -B bench.py
python3 -B bench.py --rounds 11 > local-results.md
```

```python
from random import Random
from rankmerge import Plan, online
from lottery import Lottery, expected_bound
from probes import below, changed

# Twelve blocks with two competing lists of likely locations.
priorities = ([8, 10, 6], [8, 6, 5])
plan = Plan(12, *priorities)
values = list(range(48))
values[24] = -1
test = below(plan.n, 4, values)
assert online(12, test, *priorities)
assert plan.search(test)

# Reuse a prepared traversal on different inputs with the same block layout.
ready = plan.prepare()
assert ready(test)
assert not ready(below(plan.n, 4, list(range(48))))
before = bytes(range(47))
after = before[:-1] + b"!"
assert ready(changed(plan.n, 4, before, after))

# Optionally trade a worst-case guarantee for an optimal expected guarantee.
ratio, prefix_size = expected_bound(plan)
draw = Lottery(plan)
assert draw.search(test, Random(7))
```

## Contract

- Number the blocks from zero. Supply any finite iterables of valid block IDs. The ordinary ascending scan always participates, so three supplied priorities make four competitors. Each list keeps the first mention of every ID and implicitly appends all omissions in ascending order.
- Provide `test(lo, hi)` returning whether any block in the half-open interval matches. It must answer the same exact question on stable, random-access data regardless of visit order. Empty domains return false. Exceptions from reached probes propagate.
- This is an existence test. A leftmost occurrence, stateful traversal, changing input or incompatible tests need other contracts. Use a common partition, with any boundary lookahead required by the predicate.
- `changed` compares equal-length immutable byte strings using a view and native prefix checks. Test for unequal lengths first. `below` expects a list or tuple of totally ordered numbers without NaNs. Its slice can copy many references. Both helpers check the layout and allow a short last block.

## Which route to use

**One query or lazy hints.** `online(n, test, *orders)` stops reading suggestions on success. It consumes one distinct recommendation per live priority per round. A suggestion already retired uses that turn. After the hints finish it combines untouched gaps. Only consumed IDs are validated. Ties follow priority order.

**Stable priorities.** `Plan(n, *orders)` validates all supplied IDs. It stores early promotions and contiguous stretches of the resulting permutation, breaking ties by block ID. `plan.blocks()` yields individual IDs. `plan.ranges()` streams bounded batches. `plan.search(test)` searches without storing batches. `plan.prepare()` materializes the ranges for repeated use. These interfaces charge the entire final range even on success.

**Randomized option.** `expected_bound(plan)` reports the best expected work ratio and number of positions to mix. `Lottery(plan)` compiles a prefix permutation and a fixed tail. Each search uses a fresh draw. The expectation assumes independent uniform draws and a match set fixed before the draw. A single run may cost more. Drawing can also cost more CPU time than the work saved. On the block 385 fixture, the expected charge drops from 7 to 90/17 blocks, yet the frame query took 5.01 µs against 2.00 µs for deterministic packing.

## Guarantee and cost

If the best solo scan finds a match at position r, the merged scan assigns at most C times r blocks. For each t, count the distinct blocks in the first t positions of all orders. The largest such count divided by its t is C. This is the smallest possible deterministic worst-case factor, at most the number of competitors. The [proof and randomized construction](BOUNDS.md) give the matching lower bounds. These guarantees concern assigned work. Arbitrary callback times have no such guarantee.

For H supplied mentions, k competitors and p promoted blocks, planning takes expected O(k + H + p log(p + 1)) operations with ordinary hashing. Retained plan space is O(1 + p) words. A temporary set holds one priority's distinct mentions. The dense path uses flat ranks once at least one third of IDs are promoted. Online search keeps distinct mentions per live priority and pending promotions, with no array proportional to the entire domain.

Preparation adds space and time proportional to the number of batches. With a factor of at least two this is O(1 + p + log(n + 1)). Identical orders have an exact factor of one, forcing singleton batches. Stream such a plan or use `plan.prepare(2)` to allow larger groups. Any explicit factor must be an integer or `Fraction` at least `plan.optimum`. The lottery adds O(m) compilation space and O(m) work per draw for m mixed slots. It generates the fixed tail lazily below factor two.

## Measurements and controls

[Recorded output](RESULTS.md) includes all cases, per-query costs, setup and traced allocations. The two generated workloads have 512 blocks. Frames compare two separately allocated 2,097,137-byte snapshots with unique 4 KiB pages. Stock checks 65,525 distinct shuffled counts in blocks of 128. Each hit changes one byte or makes one count negative. The front, second, recent, tight, shared and unlisted cases place the hit in blocks 0, 128, 384, 385, 257 and 479 respectively. These are diagnostic cases. No frequency distribution is implied.

| Label | Operation |
|---|---|
| native | Whole byte inequality or built-in minimum |
| linear | Ascending frame blocks or an early-exit Python loop over stock |
| solo | First supplied priority, then its ascending remainder |
| repeat | Four independent scans interleaved until a match or one scan completes |
| atomic | Prepared best-rank order, one callback per block |
| guard | Probe block zero and all hinted IDs in fused physical order, then call native on the entire input if needed |
| online | One-shot merge including iterator and scheduling costs |
| fresh | Build a plan and search, generating batches on demand |
| packed | Run precomputed deterministic ranges |
| draw | Draw and search from a prepared lottery |

All timed queries include their own probe creation when needed. Inputs and reusable schedules are prepared before timing unless listed otherwise. The benchmark uses two warm-ups, calibrated repetition counts and shuffled method order. Construction is timed separately. A second pass records live and peak Python allocations with `tracemalloc`, excluding input generation. They measure allocations visible to the Python tracer. Dense zip is an optimized control using full permutations, native interleaving and dictionary deduplication. It produces individual IDs without validating them or computing a guarantee.

For the match in block 128, packed checks took 0.80 µs on frames and 2.92 µs on stock, against 13.27 µs and 513 µs for native. The simpler guard took 1.22 µs and 8.88 µs. A correct first guess can beat the merger. At block 384 the solo frame query took 0.51 µs against 1.04 µs packed. Native also won both misses. On a stock miss the slice-based probe peaked at 128,616 additional bytes against 48 for the native minimum. Use the standalone timings and expected hit distribution when deciding whether to prepare a plan.
