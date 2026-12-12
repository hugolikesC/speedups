# Ordered aggregates under batched point replacements

A price series, a pipeline of transformations or a sequence of measurements may change a few records at a time. This lab maintains one exact answer for the complete sequence after each batch. It supports a fixed length, arbitrary replacement order, and operations where the left and right arguments matter.

The implementation uses only the Python standard library. From this directory run

```sh
python3 -B check.py
python3 -B bench.py --smoke
python3 -B bench.py --trials 7 > local.json
```

`results.json` is the recorded full run. `SUMMARY.md` interprets the timings. The full suite uses 8,192 records by default. To change the size, add `--n 16384` or another value at least 64. Smoke mode uses 257 records, one timed trial and at most three batches per workload.

## Use

```python
from aggregate import Aggregate, BlockAggregate
from operations import affine, compose, affine_fold

# Each (a, b) maps x to a*x+b modulo 1,000,000,007.
rows = [(2, 1), (3, 4), (1, 5)]
tree = Aggregate(rows, compose, (1, 0), project=affine)
blocks = BlockAggregate(rows, compose, (1, 0), affine_fold, width=32)

for store in (tree, blocks):
    assert store.value == (6, 12)
    assert store.apply([(1, (7, 1)), (1, (2, 3))]) == (4, 10)
    assert store.apply([]) == (4, 10)
```

Use `Aggregate(records, combine, identity, project=...)` for the general case. Without a projector, each record already represents a leaf. `BlockAggregate(records, combine, identity, summarize, width=32)` requires a fast ordered scan over a nonempty list of raw records. It must return exactly what a fold over the projected block would return. It may fuse projection with reduction. It must neither retain nor mutate the list.

`apply` consumes a finite iterable of `(position, record)` pairs. Positions use Python's integer index protocol, starting at zero. Negative and out-of-bounds positions raise `IndexError`. Only the final write to a position matters, and only the final answer is visible. Earlier overwritten records need no projection. Read `.value` at any time between calls. For an empty sequence the answer is `identity`. `.last` reports the selected strategy and combine calls, with distinct written positions on the general tree or block and record scan counts on the blocked version.

## Exactness contract

- `combine` must be associative with the supplied two-sided identity on the aggregate domain. Commutativity is unnecessary. Ordinary floating-point addition can change when regrouped, so it generally fails this contract.
- All callbacks must be pure. Keep records and returned aggregates immutable and stable. Both constructors accept `prune=False` to avoid skipping equal summaries. With the default `prune=True`, equal values must be interchangeable under every future merge and observation, including the returned answer. Beware of signed zero, cross-type equality and custom equality methods.
- Use one caller at a time, without reentrancy from callbacks or iterators. Invalid positions, interrupted input and ordinary callback exceptions leave the index usable at its previous value. A callback raising `StopIteration` reports a `RuntimeError`, including during paired scans. Side effects outside the index cannot be rolled back.

Every node summarizes an adjacent interval in original order. The parent combines the left interval before the right and carries an unpaired last child unchanged. This gives the ordered fold by induction, under associativity. After a batch, a node outside every edited path keeps the same interval. A repaired child whose value is interchangeable with its old value needs no further propagation. Larger repairs recompute aligned intervals or rebuild the remaining levels from the current row. A block with an unchanged summary still retains its newly written records for later edits.

## Costs and choices

With constant-size values, constant-cost operations and ordinary dictionary performance, setup is linear in sequence length `n`. A nonempty tree builds with `n-1` merges. Storage is linear, including temporary staging space. The answer costs constant time to read. For `k` writes affecting `d` positions, the general tree spends expected `O(k)` collecting writes, then at most `O(d log(n+1))` on sorting and repair. Dense rebuilds use `O(n)` work. A journal saves replaced values for rollback.

- A general patch covering at least half the leaves and eight positions stages a fresh leaf row. A smaller patch sorts the changed indices. A single remaining path ascends directly.
- With at least eight changed nodes, a span at most twice their count and at most half the row is rebuilt as one aligned slice. Otherwise, at least one quarter of the row triggers a rebuild of all higher levels. The fallback visits each affected parent once. `adaptive=False` disables the three bulk shortcuts.
- The blocked version normally copies and rescans only touched blocks. For `b` such blocks of width `w`, this reads at most `b*w` records plus upper tree repair. A list or tuple with at least `n/2` writes at `n >= max(64, 8*w)` instead stages a flat copy and refreshes every block. Iterators always take the touched-block route. Repeated writes can fool the raw length test.

Widths and cutoffs are heuristics. The blocked version favors cheap fused scans and clustered edits. The general tree avoids rescanning neighbors when projection is expensive. Straight recomputation, fixed trees and algebraic updates each win some regimes.

## Comparisons and checks

`operations.py` supplies ordered affine composition, maximum contiguous sum with the empty interval allowed, and exact integer addition. The second operation keeps total, best prefix, best suffix and best contiguous sum. Its parent takes the best of the two child intervals and the left suffix plus right prefix. `check.py` independently checks all four fields by enumerating short intervals, checks affine evaluation and algebraic laws, replays tuple concatenation on ragged trees, counts merges and scans, and injects callback failures.

`controls.py` provides these timed controls on valid inputs. They can write in place without the candidates' rollback guarantees.

| Name | Work performed |
| --- | --- |
| `full`, `leaves` | Fold all projected records, with fresh projections or cached leaves |
| `specialized` | One hand-written affine or maximum-subarray scan, or built-in `sum` |
| `point_tree`, `dirty_tree` | Flat fixed tree updated per write, or batched general tree without bulk shortcuts |
| `blocks_sqrt`, `blocks16`, `blocks32` | Rescan touched blocks and fold all block summaries if needed |
| `block_point`, `block_point32`, `block_local32` | Rescan 16- or 32-record blocks and repair a fixed point tree, including a variant caching the latest block |
| `sum_delta` | Update the running sum by new minus old for each write |

`adaptive` and `blocked` are the two candidate methods. `workloads.py` generates single edits, scattered edits, contiguous changes, cancellation pairs, shuffled replacements, a mixed stream, bursts and repeated overwrites. The independent oracle processes every assignment in order, then scans raw data using separate code. For instance, it evaluates affine maps on zero and one to recover both coefficients. Every trial checks the initial answer, every batch result and the stored final value.

`bench.py` discards one warm-up per method per stream and shuffles method order in each round. `setup` builds fresh state and reads the initial answer. `updates` includes input validation, maintenance and collection of batch results. `total` includes both phases. `verified_total` also includes comparison with the precomputed oracle answers. Input generation and oracle construction are outside all method times. The report gives the separate oracle cost, nanosecond samples, median milliseconds, and ratios of control time to candidate time. Ratios above one favor the candidate. Each best control is selected after measurement for that particular phase and case. Merge and scan counts come from an extra untimed replay and exclude setup.
