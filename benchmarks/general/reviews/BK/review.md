# When two-sided cache validation pays

**Verdict — a useful niche optimization.** The per-query bound survives review.
It controls how long a validator searches for evidence. It gives no comparable
bound on the total cost of validating many queries against the same writes,
releasing old dependencies or recomputing after misses.

## Test and reasoning

The store exposes serialized integer writes and pure queries whose only
changing inputs come through the reader. Compare answers by immutable
content and order. If every old read still has the same value, induction
replays even the data-dependent addresses. If one differs, the first differing
distinct read in execution order must still be reached. The two-sided
validator checks the next old read before the next new write lookup.
Consequently each walk visits at most the minimum of distinct old reads,
distinct written keys since validation and first mismatch rank. Timestamp
lookahead costs at most one more. This argument covers the alternating walk
and its guarded validations, excluding one-sided controls.

The new application expands document templates. Each page reads a shared
style, selects one of two field banks, then emits the style and 64 ordered
slots followed by slots 3, 1, 3, 0. A disabled style yields an empty page. An enabled page
takes 70 reads of 66 distinct cells. The mixed stream changes banks, switches
styles, repeats pulls, includes a constant query, and crosses buffer capacity.
Every engine receives one operation at a time. Full tuples are checked at
return and again after later writes and disposal of the engine.

## Independent competitor

`Subscribers` tracks the number of mismatches for each cached query. For each
distinct cell it read, subscribe the query with the saved value. On a write
add the new mismatch indicator and subtract the old one for each subscriber.
A reversal cancels exactly. Zero certifies a hit. Otherwise unlink that query,
recompute and install the new dependencies. Multiple reads generate one
subscription and retain all their output occurrences.

All engines copy 2,065 cell references and hold 16 query references (17 in
two tests). The race adds three query-slot arrays and one ordered index.
Subscribers adds two arrays and a sparse reverse index. Cold evaluation of
all 16 pages takes 1,120 reads and 1,120 trace assignments, leaving 1,056
distinct entries. Subscribers also installs 1,056 reverse entries in 1,041
buckets. On each rebuild, its added and dropped counts imply one additional
reverse insertion or deletion per trace entry, including a bucket lookup.
Each physical put costs one bucket lookup and each subscriber visit costs
two value tests and a counter update. Each warm pull tests one count.

## Work including cold pulls

Race candidates are recent trace lookups plus old-order comparisons.
Timestamps and extra value tests on intersecting recent keys are separate.
Race also maintains the ordered index once per put. Subscriber visits count
affected queries at write time. Unwrapped subscribers and race perform the
same callback reads here. These columns have different units.

| Case | Puts / pulls | Direct reads | Race reads | Candidates | Stamps | Intersections | Subscriber visits |
|---|---:|---:|---:|---:|---:|---:|---:|
| One inactive field | 16 / 272 | 19040 | 1120 | 256 | 256 | 0 | 0 |
| 64 inactive fields | 1024 / 272 | 19040 | 1120 | 32512 | 16384 | 0 | 0 |
| Restored preview | 4096 / 272 | 19040 | 1120 | 16128 | 8192 | 752 | 6016 |
| Shared style, one reader per edit | 16 / 32 | 2240 | 1680 | 16 | 16 | 16 | 256 |
| Changed field first | 1024 / 17 | 1190 | 1190 | 2032 | 1024 | 16 | 16 |
| Changed field last | 1024 / 17 | 1190 | 1190 | 16 | 16 | 16 | 16 |
| Disable and reenable pages | 1040 / 272 | 10208 | 10208 | 512 | 512 | 0 | 256 |

The one-field case avoids 17,920 callback reads. With 64 inactive fields,
all 256 warm pulls still hit, but each independently walks 64 recent and
63 old keys. Subscribers pays 1,024 empty bucket lookups and 256 count
tests after setup. Conversely a shared field touches all 16 subscribers
even when only one is queried. The race guard cuts 32,512 candidates to
8,128 on the inactive block while increasing reads to 14,560.

The paired order test permutes the same 64 writes each round. All replies
and all 17 callbacks are identical. The search cost changes from 127 to one
candidate per warm pull. Neither ordering saves a callback. Both install
1,122 distinct entries and discard 1,056. Toggling the style also saves no
callbacks and discards 8,576 entries despite short validations. Use direct
execution for cheap queries with consistent invalidation. A cache pays only
when skipped evaluations cover recording, validation, write maintenance,
dispatch and releases. Live entries at teardown equal additions minus drops.

## Improvement for repeated speculative writes

`Fold` is an optional bounded write buffer for either cache. Inside the wrapper
only pulls can observe the store. Keep the final value of each pending key,
reinserting on overwrite to preserve last-write order. Before any pull,
forward only net changes. On a 65th distinct key, drain and pass through
until the next pull. This bounds extra retained entries and limits overhead
on streams of distinct writes. Every flush leaves the same observable cells
as serial execution. Avoid this transformation for write observers, auditing,
per-write side effects or direct access to the wrapped store.

In the preview test, 16 blocks of eight revisions return a shared style and
31 fields to their original values. All 4,096 writes individually change
a value. Fold pays 4,096 dictionary pop attempts (3,584 removals), 4,096
assignments, 512 final comparisons and 512 entries cleared in 16 flushes,
plus a buffer check per pull.
Peak occupancy is 32. No physical puts, race candidates, timestamp checks
or subscriber visits remain. The 1,120 cold reads and 256 hits are unchanged.

There is a real regression even with last-write ordering. In `reassert`,
a status pull reads only the style but forces a changed field to flush.
The next block ends by reasserting that value after 63 unrelated changes.
The write is redundant for the store but would have moved a decisive
key to the front of the validator. Over 34 pulls, Fold reduces 1,040
physical writes to 1,024 while raising race candidates from 47 to 2,063.
It also pays 1,040 pop attempts, assignments and final comparisons.
Enable buffering for known speculative bursts. Avoid it when writes are
usually distinct or when reassertion is a useful recency signal.

## Replay

Use CPython 3.10+ with assertions enabled. Run `python3 -B independent.py`
for the standalone direct, subscription and buffered methods. With the
reviewed `experiment.py` directory on `PYTHONPATH`, run
`python3 -B independent.py --target` to add the race, guard and buffered
race. Per-method puts are forwarded writes. The case header counts public
puts. The program lists tracking, maintenance, releases and final index
sizes. No elapsed-time conclusion follows from these operation counts.

The alternatives use familiar reverse dependency tracking and write
coalescing. The useful distinction here is which side pays for validation
and when an apparently redundant write still helps search order.
