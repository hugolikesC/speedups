# Recheck a failed condition once for several ordered rules

A row that failed a test on a previous record can suggest which test to try
first. If that test fails again, the same answer can also eliminate later
rows, even when those rows would have tried different tests first. Store
only links learned from actual failures. No full index of guard terms is
required.

## Contract

Construct `Program(rows, Counts())` from a tuple of `(guard, action)` pairs.
A guard is a tuple of integer test keys interpreted as a conjunction. Empty
guards pass. For each `apply(record, test, step, state)`, start at position
zero. At each passing occurrence call `step(state, action, position)` to
obtain the next state and a stop flag. Return the final state, the complete
tuple of `(position, action, new_state)` entries and the stopping position
or `None`. Repeated rows count separately. State transitions can depend on
the entire preceding action sequence and need not commute.

Use immutable data, total deterministic callbacks and sequential calls
without reentry. Within one call, `test(record, key)` is a pure Boolean
independent of position and action state. Tests may be statistically
correlated. The identity or evaluation order of failed tests is unobservable.
An action changing a field read by a later guard breaks this contract, as
does an API reporting the first failed test. For example, moving a check
for a nonzero value after a division by that value can raise an exception.

Applications include cascading styles with selectors on an immutable
element, first-matching parcel routing with destination and size filters,
and image processing pipelines where source metadata selects ordered
transforms. A resize followed by a crop can differ from a crop followed
by a resize. Eligibility must use the original metadata in this example.

## Method and invariant

1. Keep blocks of at most 32 occurrences. Scan each new block in source
   order with a per-call dictionary of test results. Only a rejection arms
   training for the next visit. One-shot blocks allocate no hint arrays.
2. In an armed block take the lowest live bit. Try up to two previously
   learned failing keys for that row, newest registration first. If both
   pass, scan the original guard. Repeated probes use the dictionary. On
   a new failure, register the key and evict the oldest if necessary.
3. Each key has a local mask containing exactly the rows retaining it.
   Every set bit therefore certifies membership of the key in that guard.
   A **current** false result clears all those bits. A pass consumes only
   the current occurrence. Discard all test results at the end of the call.
4. `splice(pos, remove, insert)` replaces a valid half-open range with a
   tuple of rows between calls. Repack the boundary fragments and insertion,
   dropping affected hints. Reuse intact blocks and compute global positions
   from current lengths. Local bit positions in reused blocks never change.

Every discarded row fails a required condition. Inductively the next pass
is the earliest remaining pass in the original ordering, with identical
state and stop behavior. A stop prevents probing any later occurrence.
No test prediction can itself remove a row.

## Work and break-even

For N rows setup packs N references without scanning guard terms. Retained
learning uses at most 2N links, one slot per armed and trained row, and
at most 2N nonempty masks. Per call add one dictionary entry per distinct
tested key and space for the returned trace. With bounded keys and expected
constant-time dictionaries, processing costs O(rows examined + test reads
+ blocks entered + newly initialized slots) plus callback costs. A guard
of length L takes at most L + 2 reads. A registration needs one mask lookup
and write, plus up to four dictionary operations for an eviction. Each
active selection uses a low-bit extraction and each rejection one mask
lookup and clear. Counts report each of these events separately.

For K blocks and I inserted rows, endpoint search and changing the directory
cost O(K) worst case. Boundary slicing, concatenation and packing cost
O(I + 32) plus releasing the removed slots and their hints. Many small
deletions can leave K near N. The counters measure logical slots and suffix
index changes, excluding intermediate tuple copies and allocator behavior.

A useful decision test is whether saved callback work plus avoided memo
reads and row visits covers packing, bit operations, hint maintenance and
edit repair. For disjoint keys disable masks with `group=False`. For cheap
tests, rapidly rotating failures or mostly single-use rules, use the flat
interpreter. A known common selective condition could also be put first
statically. The baseline uses original order. Drift also admits an exact
fixed-order comparison below.

## Deterministic replay

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with Python 3.10+. Direct scans in source order. Memo adds per-call sharing.
Pair adds two hints with no group clearing. Groups enables the masks. Each
row below covers 48 calls including training, with 96 initial rules except
16 for churn. Every method must match the direct output including the
action trace and stop. Numbers count predicate callbacks, with visits
shown separately. They do not measure elapsed time.

| Stream | Direct | Memo | Pair | Groups | Rows examined, memo → groups |
|---|---:|---:|---:|---:|---:|
| Drift | 20736 | 20736 | 7860 | 7860 | 4608 → 4608 |
| Alternating | 34560 | 27936 | 2020 | 2020 | 4608 → 828 |
| Overlap | 7008 | 4708 | 4712 | 2780 | 4608 → 2676 |
| Edits | 29880 | 24984 | 10134 | 10134 | 4284 → 2198 |
| All pass | 36864 | 28032 | 28032 | 28032 | 4608 → 4608 |
| Reversal | 36672 | 28024 | 28028 | 28028 | 4608 → 4608 |
| Rotation | 9216 | 9216 | 13536 | 13536 | 4608 → 4608 |
| Churn | 768 | 753 | 753 | 753 | 768 → 768 |

Drift rotates one failure through all eight private keys every six calls.
Each key fails equally often, so any fixed per-row ordering takes 20,736
calls. Alternating switches between two shared failures behind six private
checks. Masks reduce pair reads from 8,736 to 3,024 with 732 clears and
192 registrations. Overlap alternates private and shared failures after
two shared records. A shared failure skips later private probes. Relative
to pair, grouping breaks even here when 1,932 avoided callbacks, 3,864
avoided memo checks and 1,932 saved row selections cover 2,580 mask
clears and the cost of adding 192 links to the masks. Count the callback
body separately from its dictionary access.

Edits alternates front insertion and deletion. All 1,152 action entries
match across 48 edits. Groups packs 857 slots including setup, retires
761, inspects 72 directory entries and shifts two block references.
Churn replaces a row on every call and packs 784 slots for no gain over
memo. Reversal switches to all passes after three calls and keeps probing
stale hints. Rotation cycles among three private failures per row, so
two hints repeatedly miss and cause 4,320 evictions.

## Related techniques

This combines familiar short-circuit predicate ordering, recent-failure
heuristics, per-record memoization, inverted bitmaps and blocked sequence
editing. The distinction worth testing is that the inverted links cover
only observed rejection reasons and are consulted at the first pending
occurrence. This is an engineering combination with no priority claim.
