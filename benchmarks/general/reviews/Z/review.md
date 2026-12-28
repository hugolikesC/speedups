# Queued history reads under edit bursts

**Verdict — a niche optimization.** Combining overlapping histories can save
substantial work on an unindexed log. A strong per-slot competitor matches
the new method on one slot, and a short change in edit density can make the
new method much worse than the original. These are counts of work on
synthetic histories. They establish no elapsed-time or broad application gain.

## New application and contract

A text editor serves historical previews of short notes. Opening a note in a
reused tab replaces its entire value. A local edit splices bytes at a position,
deletes a specified number there and truncates the result to 80 bytes.
Positions past the end append. The initial note is empty. A request
`(cut, slot)` returns the immutable bytes after the first `cut` records.
Every cut, duplicate and output ordinal matters. This model requires an
explicit assignment when a tab changes occupants. It excludes cross-tab
edits, unrecorded moves and unbounded document storage.

The generic methods take a frozen, random-access sequence of
`(slot, is_assignment, argument)` records, one bounded batch of reads, an
initial value, a pure deterministic slot-local transition and a fresh
`Work()`. States may be `None` and must be immutable. Only reply values
and order are observable. No transition inverse or persistent index is
assumed. The caller bounds the batch and chooses nonnegative capacities.

## Competing methods

- **Gaps** groups by slot, sorts those reads and starts each interval at the
  previous answer. Look backward only to that cut or the latest assignment.
  Save matching edits, then apply them in chronological order. If the buffer
  fills, process the unread part of that gap forward. Each row is read at
  most once per slot. Different slots can repeat a large scan.
- **Merged** sorts all reads by cut and walks backward once, jumping to
  the next request whenever no slot is pending. For each pending slot,
  record a read's ordinal and current edit-stack length. A matching
  assignment supplies the seed. Pop edits up to each saved length, oldest
  read first. Every popped edit therefore lies after the assignment and
  before that observation. Write answers at the original ordinals.
- The frozen **bounded** method searches backward for assignments for up
  to one eighth of the maximum cut, then replays the relevant intervals
  forward. **Sweep** is its simple one-pass sparse forward alternative.
  Both run directly from the unchanged reference source when supplied.

### What happens when the shared buffer fills

On an additional relevant edit at index p, keep it in hand. Use one forward
sweep for outstanding reads at cuts up to p and for the states needed by
the pending stacks at p. Apply row p once, **after** reads at cut p, then
drain the stacks. Processed suffixes need no reread.

A further improvement probes at most 32 rows before the earliest remaining
cut for assignments. Start each matched slot from its latest such seed.
Skip the entire earlier prefix only when every required slot was seeded.
Otherwise replay from zero, ignoring rows before each known seed. This is
safe because no outstanding earlier answer can observe a discarded row.
For 33 edits the version without this probe needed 12,288 visits and
1,059 edits across the three runs. With the probe it used 120 visits and
99 edits. The demonstration prints both variants.

## Evidence

Each table cell gives **record visits / transition calls** summed over
three different histories, seeds 17, 83 and 293. Each history has 4,096
rows and 32 queued reads, so each cell covers 96 complete answers. Bursts
use four reassigned slots in 16 epochs amid 3,712 one-off slots. Four
separated epochs are queried in shuffled order. Missing replaces a read
with one absent slot. Single uses only one slot across all epochs. Dense
replaces the tail with four opens followed by the indicated number of
interleaved edits and asks for eight cuts per slot.

| Family | Sweep | Frozen bounded | Gaps | Merged |
|---|---:|---:|---:|---:|
| Bursts | 12264 / 960 | 7563 / 480 | 10930 / 240 | 2907 / 240 |
| Missing | 12288 / 957 | 13827 / 717 | 23067 / 237 | 12288 / 237 |
| Single | 12180 / 240 | 13427 / 240 | 10115 / 240 | 10115 / 240 |
| Dense 32 | 12288 / 1056 | 216 / 96 | 414 / 96 | 108 / 96 |
| Dense 33 | 12288 / 1059 | 222 / 99 | 426 / 99 | 120 / 99 |
| Dense 96 | 12288 / 1230 | 600 / 288 | 1182 / 288 | 345 / 288 |
| Dense 224 | 12288 / 1575 | 1368 / 672 | 2718 / 672 | 777 / 672 |
| Dense 232 | 12288 / 1596 | 1416 / 696 | 2814 / 696 | 12384 / 921 |
| Dense 256 | 12288 / 1668 | 1560 / 768 | 3102 / 768 | 12384 / 1668 |

**Counterexample.** On Dense 224 the first read is 28 edits after four
opens. The 32-row probe finds all four. On Dense 232 the first read follows
29 edits. Missing just one opening forces a full prefix sweep. On Dense
256 all four openings are missed and even sweep saves the probe overhead.
A larger fixed lookback shifts this failure boundary.

## Costs and selection

For B requests, K requested slots, maximum cut M, buffer capacity C and
lookback L, merged visits at most M + L rows. Discovery and forward replay
are disjoint except for the L probes. Gaps visits at most K times M rows.
Both add O(B log B) sorting work and use O(B + K + C) auxiliary references
with bounded states. Dictionary costs assume ordinary integer keys and
expected constant-cost lookups. No state is cached between batches.

The printed counters separate probes, backward and forward visits, actual
callback calls, explicit slot comparisons, row and setup dictionary accesses,
sort comparisons, saved edit references, spills and peak occupancy.
Each pushed argument is also read once. Merged writes and consumes one
marker per activated read. The frozen method's marker column counts spans
instead. Peak keys is the largest individual table. Pending and prefix
tables may coexist on a spill, with up to K entries each. The in-hand
record is additional to the buffer. A dictionary operation is counted
once regardless of internal comparisons. Inputs, result construction,
test instrumentation and the oracle are outside the cache budget.

On Bursts, merged uses 2,907 backward visits, 2,907 row and 96 planning
dictionary accesses, 364 sort comparisons, 96 read markers and 240 edit
pushes with at most 20 argument references queued. Gaps uses 10,930 slot
comparisons, 96 planning accesses, 215 sort comparisons and 240 pushes
with a peak of four. Both produce the same 240 transitions. Merging
pays when saving 8,023 visits and the direct comparisons outweighs the
dictionary lookups, extra 149 sort comparisons and marker handling.
For a single slot a linear check of B request keys can select gaps and
avoid per-row dictionary work. Known dense histories with nearby opens
favor the original bounded search. There is no free universal chooser.

## Replay

Run `python3 -B independent.py` for the standalone demonstration. Append
the directory containing the frozen `experiment.py` as its only argument
to include the two reference methods. Both modes check all 1,024 five-row
histories over four record kinds at capacities 0, 1, 3 and 5. A fresh
forward oracle checks complete ordered replies, including ties and empty
states. The demonstration rechecks every saved reply after subsequent
cases and independently records row accesses and callback calls.
