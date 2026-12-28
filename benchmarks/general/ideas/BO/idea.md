# Maintaining a first match across edits

Cache one index. A first hit certifies both a matching window and the absence of any earlier match. A miss certifies every window. A splice tells us which parts of that evidence still hold, even if the suffix moved.

## Contract

```python
from experiment import watch

text = bytearray(b"aXbc...abc")
first, replace = watch(text, text.find, b"abc", 3)
print(first, replace(1, 2, b""))  # 7 0
```

The answer is the least start of a matching window of fixed width `w >= 1`, or −1. The predicate must depend only on the ordered contents of the window and a fixed key. The bound `find(key, start=0, end=...)` searches whole windows in that element slice, clipping the exclusive end to the current length. It must be deterministic and free of observable side effects.

Use sequential `replace(lo, hi, block)` calls with valid nonnegative bounds, a separate sized block and ordinary contiguous slice assignment. Each mutates the sequence and returns the new answer. All changes must pass through this function, including changes to values inside a window. Edits already supply their bounds. Recovering them by comparing snapshots can consume the entire saving.

Examples include a text editor locating a delimiter, a resource allocator locating the first vacant slot, and a sensor monitor locating the first excessive jump between consecutive samples. Position-dependent tests, variable context and mutable external filters can invalidate the argument.

## Repair and cost

Let `p` be the previous answer, `a = max(0, lo - w + 1)` and `e = lo + len(block)`.

1. If a hit ends at or before `lo`, return it. Its entire determining prefix survived.
2. Otherwise every start below `a` still fails. If a hit started before `hi`, it was touched. Search once from `a` to the end because later hits are unknown.
3. In all other cases a new start `j >= e` has exactly the old window at `j + hi - e`. The suffix therefore has either no hit or a known first hit at `p + e - hi`. Search only starts in `[a, e)` before using that answer. Pass `e + w - 1` as the element end to include windows crossing the right boundary.

The example above shows why merely shifting a surviving hit is unsafe. Deletion creates an earlier match across the seam.

Both versions pay for the initial search and identical splices. The watcher retains three additional integers (index, width, overlap) and no old sequence. Each edit needs constant arithmetic, no dependency traversal and at most one search. Step 3 has at most `len(block) + w - 1` candidate starts. Step 2 may search the whole sequence. No search considers a larger logical span than a direct scan. Actual native search work depends on the implementation. Moving a long suffix may dominate both versions.

## Evidence and crossover

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory. The first compares every answer and final sequence. The second checks 100,254 exhaustive single splices and every intermediate sequence on 1,656 trace edits without counters.

Each row excludes one identical initial search. Span counts starts through the first match or exhaustion. These are slots considered by `list.index` and exact predicate evaluations for the sensor. For `bytearray.find` they describe the logical range only, since native searches can skip positions. The last column counts edits taking steps 1/2/3 and additional cached index writes.

| Trace | Edits | Calls direct → watch | Span direct → watch | Steps 1/2/3, writes |
|---|---:|---:|---:|---:|
| Editor | 128 | 128 → 64 | 524448 → 160 | 32/0/96, 96 |
| Slots | 128 | 128 → 96 | 522848 → 576 | 32/32/64, 96 |
| Sensor | 120 | 120 → 96 | 343992 → 73848 | 24/24/72, 96 |
| First hit alternates between ends | 128 | 128 → 128 | 262208 → 262208 | 0/64/64, 128 |
| Whole table replaced | 128 | 128 → 128 | 524288 → 524288 | 0/0/128, 0 |

The slots trace saves 4,080.25 visits per edit but adds 32 caught lookup failures across 128 edits. The editor has 64 length-changing edits with 4,352 suffix bytes each potentially subject to movement. Both negative traces add bookkeeping without reducing calls or span.

For the built-in crossover, `miss-N` changes one occupied slot per edit in a full N-slot table. Each method makes 128 calls with 128 misses. Direct inspects 128N slots and watch inspects 128. If the extra Python work including amortized setup costs H failed slot tests per edit, watch wins in a linear cost model exactly when **N − 1 > H**. At N = 1, 8, 33, 34 and 4096 the available budgets are 0, 7, 32, 33 and 4095 tests. No elapsed-time threshold follows from these counts.

For an illustrative budget of 32, `cutoff=33` selects the plain function once if the initial span is at most 33, avoiding per-edit guards on that path. This heuristic also declines the alternating case. It misses an opportunity on `cold-start`, where the first slot immediately fills and remains occupied. Gated and direct inspect 524,288 slots versus 4,223 for watch. Known whole-table streams can use `direct` outright.

This draws on memoization, incremental view maintenance and the practice of extending invalidated editor regions by pattern overlap. No novelty or timing claim is intended.
