# Retaining a first match across edits

The first match at index h proves two facts. All earlier starts fail, and the window at h succeeds. A miss proves every start fails. The result itself therefore serves as a reusable certificate. A point edit often leaves enough evidence to answer the next query with two comparisons or one small bounded search. Even when the witness is lost, the proven prefix can survive.

## Contract

`repair(data, writes, find, key, width, floor=32)` and `direct(data, writes, find, key)` return a list containing the initial answer and the answer after **every** assignment in order. Both mutate the supplied fixed-length list or bytearray. Each write is a pair of a nonnegative in-range index and a valid plain integer. The loop owns the data exclusively, consumes writes once and sees no future writes.

For n cells and fixed width w in 1..n, a match at j depends only on the w cells starting at j and a constant key. Bind the finder to the same data. Its `find(key, start=0, stop=n)` returns the first matching start whose entire window lies in the half-open bounds, clipping stop to n. Absence gives −1. Evaluation must be deterministic, free of side effects and independent of search bounds. At width one the predicate must be exactly integer equality to the key. Pass an integer byte value in this case.

Examples include locating an available storage slot with `list.index`, a saturated pixel with `bytearray.find(255)`, a record separator with `bytearray.find(b"\r\n\r\n")`, and the first excessive change between adjacent sensor values. Slot lists reserve a permanent final zero meaning append, so every invoked index search succeeds.

For example, in `bytearray(b"aaaa")` the first `b"aa"` starts at 0. Writes `[(0, 98), (3, 98), (2, 98), (0, 97)]` yield the complete list `[0, 1, 1, -1, 0]`. Overlap is allowed. A delimiter that depends on quote state from the beginning of the file would violate locality. Inserts, deletions, changing keys and edits outside the loop also invalidate this contract.

## Repair and cost

Only starts from L = max(0, i − w + 1) through min(i, n − w) can change when cell i is written.

* On a miss or a write before h, search the raw interval [L, i + w). Keep the old answer if this search misses. Any surviving witness lies strictly after the possible new starts.
* For a write inside the witness, all starts before L still fail. Search once from L through the end, covering possible earlier matches and replacements together.
* For a write after the witness, return h immediately.
* At width one, a newly matching cell wins if earlier or previously absent. A nonmatch requires a suffix search only when it replaces h. Start at i + 1 since i is known to fail. This loop needs no old-cell read, slice, auxiliary index or per-edit callback on a stable miss.

The invariant is restored in each branch. Every start in the logical linear scan through the repaired answer would also occur in a fresh scan. Each edit uses at most one finder call. The bounded case tests at most w candidate starts, the worst suffix has n − w + 1. Finder cost per candidate depends on the predicate. Total work can still be linear in n per edit for a linear finder. The certificate takes constant space beyond the common input and output list.

Both paths bind one finder, perform one initial full query, execute one assignment per write and append each result. The direct loop calls the original finder once per write. Repair adds one dispatch, the choice of loop and, for wider windows, one subtraction to set up the left offset. With a positive floor, it reads n and evaluates a size bound and up to two initial-hit comparisons. It uses the direct loop for the entire batch when `n - 2*w + 1 <= floor` or `0 <= h < floor`. The size test discounts a worst-case local window from the full candidate count. The floor of 32 is an illustrative policy. Zero disables this choice.

## Evidence and crossover

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory. The demo compares every output and final buffer with a full search after every write. It records finder calls and spans using a separate wrapper, replaying branch costs from the direct answers. The second check exercises the uninstrumented loops, overlapping binary patterns and ternary sensor sequences.

Selected counts below disable the gate. Initial spans are common. Direct calls equal writes. L and S count bounded local and suffix calls. C and A count additional loop comparisons and index additions or subtractions outside the finder.

| Case | Writes | Initial | Direct span | Repair span | L | S | C | A |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Slots | 256 | 4096 | 1048576 | 0 | 0 | 0 | 512 | 0 |
| Pixels | 256 | 4096 | 1048576 | 0 | 0 | 0 | 512 | 0 |
| Records | 256 | 1025 | 524544 | 131520 | 128 | 64 | 960 | 448 |
| Sensors | 256 | 4095 | 1048320 | 511 | 256 | 0 | 768 | 512 |
| Losing successive late slots | 255 | 3841 | 1012095 | 255 | 0 | 255 | 510 | 255 |
| Two slots | 256 | 2 | 512 | 0 | 0 | 0 | 512 | 0 |
| Early pixel toggles | 256 | 1 | 384 | 128 | 0 | 128 | 640 | 128 |
| New jump at zero | 256 | 4095 | 256 | 256 | 1 | 255 | 1023 | 512 |

Span counts candidate starts from the search lower bound through the first match or exhaustion. These are element visits for a linear list search and actual predicate evaluations for the sensor loop. For byte searches they measure logical coverage only. Native finders can skip starts, process blocks and switch algorithms. Their internal comparisons and time cannot be inferred from these counts.

For a stable pixel miss, let B(n) be the full builtin call cost and G the cost of the two Python tests with branch handling per write. Let D be the net extra setup across R writes. Repair pays if `B(n) > G + D/R`. Under an affine model `B(n) = F + c*n` with c positive, this means `n > (G + D/R - F) / c`. The 4, 16, 32, 64 and 256 byte cases trade one avoided call covering that many bytes for the same two tests. The time crossover requires machine-specific prices.

For slots, ignoring fixed call savings and setup, the exact visit budget per added comparison is n/2. At two slots this is one visit, at 4096 it is 2048. With bounded searches, count the saved calls and visits against guard costs **and** any extra argument and bound handling. A shorter search alone does not establish a speedup.

The default gate bypasses the two-slot, early-toggle and wide-miss cases. On the wide miss, forced repair covers all 524288 logical starts and adds 768 comparisons and 512 offsets. The gate can also choose poorly. If a new first jump remains at zero, both paths test one pair per write and repair adds overhead. Conversely, removing the sole initial pixel hit immediately leaves the gate on full scans for 1048576 positions, where forced repair covers 4095. The initial result gives no guarantee about later cost.

## Background

Related techniques I know include incremental view maintenance, cached witnesses in constraint propagation, dirty-region invalidation and restarting ordered scans from a known boundary. This implementation combines those familiar ideas with the bounded search interface already available on common buffers. No novelty or elapsed-time claim is intended.
