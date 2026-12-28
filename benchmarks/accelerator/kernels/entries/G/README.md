# Credit-based admission for changing integer batches

Create a processor with `kernel.make(score, post, initial, k, capacity)`. Call `apply(items, changes)` once per frame. Use `None` for an unwatched initial state or for unranked output. An empty dictionary selects watched evaluation with no fields.

## Protecting a working set

The source ring holds final answers by item. A separate ring maps intermediate scores to postprocessed values. Each has capacity C. A source hit skips both calls. With C equal to zero, equal inputs can still share work within a frame.

For each stage, let n be the input length, u the number of distinct keys and h the number of those keys with a resident slot, including stale slots. Direct evaluation can cost at most `n - u + h` extra calls at this stage compared with evaluating each distinct cache miss once. There are at most h distinct hits and exactly `n - u` duplicate positions.

When n is at least 64 and at least 4C, a bound of at most `n // 16` triggers direct evaluation without disturbing that ring. For example, the check interleaves four hot keys with a 516-position sweep containing 513 distinct keys and one resident key. At most four calls are at stake. A sweep of source keys can still produce a small set of reusable post inputs.

Frames that fit avoid a frequency histogram. On a hit, up to 32 positions refresh credits using a rotating stride. Under pressure, a new key bids its duplicate count capped at three. Higher bids go first. A rotating hand debits two credits for a repeated challenger or one for a singleton. A negative balance frees the slot. Singleton challenges together can inspect at most `max(1, C // 16)` slots, and no old slot is examined twice in one frame.

## Exactness and transfer

Decide admission **before** instrumenting field reads. Only winning keys need dependency records. With distinct, entirely new keys, equal bids make the winners a prefix, so the rest can use the ordinary reader in bulk. This separation also applies to a runtime that tracks other kinds of dependencies.

The processor copies the fields and commits changes before evaluation. A changed field retires all dependent answers and their old read edges. If every previous read is unchanged, a deterministic callback follows the same branches. A miss records the new path if retained. The frame saves hits before eviction and restores duplicate positions in input order. Stable selection on final values breaks ties by earlier position.

## Costs and limits

With ordinary hash costs, mapping takes linear work in positions plus changes, dependency processing and callback work. Ranking uses a maximum, a bounded heap or a stable sort, with worst case `O(n log n)`. For F fields and E recorded key-field pairs, persistent logical storage is `O(C + F + E)` with E at most CF. Temporary tables and invalidations use `O(n + C)` further entries. Integer sizes and table allocation overhead matter.

The bound concerns calls in the current stage. A rare missed hit can be expensive. Sampling can miss a hot subset, credits can delay a working-set change, and broad edits can invalidate every watched answer.

Run `python3 -B check.py` with Python 3.10 or later. It checks complete ordered replies, ranking ties, state changes, both capacity limits and the two directions of the dependency index.
