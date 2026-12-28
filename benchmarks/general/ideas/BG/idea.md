# Sharing ordered replays across queued edits

A batch of proposed edits may require a reply after **every** edit. Even when
the replies all differ, many of the histories can reach the same state at
the start of the same surviving stretch of work. Evaluate that stretch once
per distinct entering state. Also check for states that become equal partway
through. The sharing lasts for one stretch of one queue.

## Contract

Pass an initial tuple, a list or tuple of `(at, drop, put, read)`, a seed state,
a transition `step(state, item)` and a fresh `Work()` to any implementation.
Each valid splice replaces `[at, at + drop)` in the **current** sequence with
tuple `put`. A true `read` requests the full left fold from the seed after
that splice. A read with no edit is legal. Return the tuple of replies in
request order and the exact final sequence, including any unobserved edits.

```python
from experiment import Work, choose, stock

data = (3, -4)
queue = ((0, 0, (), True), (0, 0, (2,), True), (1, 1, (), False))
run = choose(data, queue)
assert run(data, queue, (0, 0), stock, Work()) == (((0, 1), (1, 0)), (2, -4))
```

The queue is known before execution. A consumer may inspect all values in
order when the batch completes. A consumer that must act on an answer before
issuing the next edit needs a batch boundary there. Transitions must be total,
pure and deterministic. Use immutable inputs and hashable immutable states
whose equality implies indistinguishable results and future behavior. Include
any required position, mode or history in the state. Observable effects,
object identity, hidden mutable context and exceptions invalidate sharing.
There is no requirement of associativity, commutativity or invertibility.

## Algorithm and correctness

1. Maintain a list of source slices in a common order. Each has an interval
   of answer slots `[born, dead)`. Locate both cuts by walking only live
   lengths, splitting a slice with its original birth if necessary. Close
   deleted slices at the current answer count and insert the replacement
   there with that birth count. Increment the count **after** a requested
   read. At completion an open end denotes the final count for evaluation.
2. For every slot, filtering this list by its interval gives exactly that
   version. Splitting preserves all projections. Closing a slice preserves
   earlier ones, and inserting between the surviving neighbors changes only
   future ones. This induction uses occurrence order, so equal values never
   cause ambiguity. A zero-length lifetime needs no transition calls.
   Concatenating only open slices gives the final sequence.
3. Initialize one state per answer. Visit slices in common order. At a slice,
   advance exactly its active slots. For each, probe a slice-local dictionary
   at relative offsets 0, 1, 5, 21, 85 and so on. Block lengths quadruple
   from one. On a miss, remember the key (source position, incoming
   state). On completion, store the **end** state against every missed key
   if another slot can use it. A hit completes the slice immediately. The
   remainder of this slice is identical at that offset, so equality and
   determinism prove the hit exact. The next slice gets a fresh dictionary.
   Sparse checkpoints can miss savings without affecting correctness.

For example, let A add one and B double, starting at zero. ABA gives 3.
Insert A at zero and read AABA to get 5. Delete index 1 and read ABA to get
3 again. Keeping only the final version loses 5. Dropping a duplicate A
changes the fold. Applying both edits at original coordinates removes B.

## Exact call count

For a particular slice and block, let K be the number of distinct incoming
states at that block in a full replay of the active answers. **The algorithm
executes the block exactly K times.** The first occurrence of each state
cannot have hit at an earlier checkpoint, since the earlier matching slot
would then have reached that state too. Every subsequent occurrence hits at
this checkpoint or earlier. Thus the total C is the sum of block lengths
times their respective K values. This includes the truncated last block.
For fixed slices and fixed sets of entering states, rearranging their
processing order leaves C unchanged. Reply order remains the consumer's.

## Costs and choice

Let R count queue records, E nonempty edits, Q reads, F final items and P
slices. P is at most 1 + 3E. The simple list costs O(R + EP) for layout,
including walks, closures and reference shifts. For each slice j let L_j be
its length and V_j its active slots. Slot visits S = sum V_j are at most PQ.
The unsaved replay volume is sum L_j V_j including repeated reads. Actual
transition calls C are bounded by this volume. Dictionary probes H are
O(sum V_j log(1 + L_j)). Each store consumes one missed probe. With bounded
state, transition and ordinary dictionary costs, the sweep after layout
costs O(P + Q + F + S + H + C).
Scratch beyond inputs and outputs is O(P + Q + max V_j log(1 + L_j)).
Wide states, costly equality or poor hashing can dominate. The queue and its
source tuples stay alive for the batch.

`direct` folds at the first read and after edits, caching repeated reads.
`aligned` also
keeps a state after each live occurrence. It shifts those records with each
splice, replays from the earliest change and stops on equality inside the
unchanged suffix. The suffix begins at the larger of the replacement end and
the old suffix boundary shifted by the length change. Both baselines use
linear live sequence storage plus replies and pay for list shifts.

`choose` adds one O(R) metadata pass. Let U be aligned replay work if it never
stops early. To bound compulsory calls B, start a fresh-item count at the
initial length. Each edit changes it to `max(0, fresh - drop) + len(put)`.
Accumulate it at reads and reset it to zero. Even deleting fresh items first
leaves at least that many newly observed occurrences. Each needs a first
visit in this implementation. Thus U − B bounds possible call savings over
aligned replay. Choose direct for fewer than two reads or when direct already
meets B. Otherwise choose aligned if U − B ≤ E(E + Q), a heuristic allowance
for fragmentation. This test cannot see state convergence.

Break-even requires the cost of the transitions avoided and baseline
maintenance avoided to exceed the extra layout, slot traversal, hashing,
storage and dispatch costs. For uniform transition cost t and positive call
savings D, this means t exceeds the net extra non-transition cost divided
by D. Logical operations have different prices. A Python loop over slices
can cost more than moving many references in a built-in list operation.

## Reproduction and evidence

From this directory run `python3 -B experiment.py` and `python3 -B check.py`
with Python 3.10+. The former compares every answer and final item. The
latter checks against fresh tuple splices, counts actual callback invocations
and independently evaluates the block formula using full per-slot replay.
It also enumerates small two-edit histories, exercises tombstones, hidden
edits and empty versions, and tests longer queues with seeds 1 and 2.

Each row uses the same input for all three methods. R/Q gives records and
replies. The next three columns count transition calls. The next four count
coalesced slice scans, active slot visits, dictionary lookups and stores.
The selector uses only request metadata.

| Case | R/Q | Direct | Aligned | Coalesced | Scans | Slots | Probes | Stores | Choice |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| fields | 32/32 | 53318 | 53225 | 3395 | 193 | 96 | 77 | 16 | coalesced |
| stock | 64/32 | 60640 | 44465 | 6001 | 1524 | 1760 | 1885 | 457 | coalesced |
| posted | 96/32 | 61168 | 59797 | 6092 | 3561 | 2288 | 2412 | 547 | coalesced |
| pixel | 32/32 | 55328 | 11423 | 12521 | 193 | 96 | 204 | 143 | coalesced |
| permuted | 32/32 | 55328 | 46839 | 12521 | 193 | 96 | 204 | 143 | coalesced |
| distinct | 32/32 | 49184 | 49184 | 49184 | 128 | 64 | 224 | 217 | coalesced |
| append | 32/32 | 49680 | 1568 | 1568 | 594 | 560 | 565 | 38 | aligned |
| replace | 32/32 | 16384 | 16384 | 16384 | 130 | 32 | 0 | 0 | direct |
| tiny | 48/48 | 2304 | 1008 | 959 | 3288 | 2304 | 2302 | 918 | aligned |

The executable also reports list shifts (logical tail references moved),
writes (live items and state records for baselines, slice records for
coalescing), aligned equality tests, slice count including closed slices,
peak memo entries, calls saved by interior hits, and output sizes. Scans
include rank search, closure walks and both final slice passes. Each store
also entails a path entry. Each method reads R records and emits Q replies
and F final items. Coalescing initializes Q states and updates one per slot
visit. Baseline slice assignment also retires dropped references and aligned
creates one placeholder per inserted item. Counters exclude interpreter and
allocator internals. No elapsed-time inference follows from these counts.

- **Delimited text** tracks quoting, backslash escaping and field count.
  Variable-length labels shift a long row while alternating its parsing mode.
- **Inventory** tracks available stock and cumulative unfilled demand in
  order. Paired corrections are entered at moving ranks. The posted variant
  adds a delivery before each read. All 32 replies differ. It uses 118
  slices, 139 slice writes, 3125 shifts and at most 21 memo entries.
- **Pixel compositing** blends each layer over a pixel with integer rounding.
  Consecutive colors in a ramp often converge early, so aligned replay uses
  1098 fewer calls than the selected method. Permuting the same proposals
  makes adjacent reuse less useful. Interior hits save 42652 calls in either
  order compared with checking only the start of each slice.
- **Failures** include a different initial credit at every read that survives
  the entire log. The selector chooses sharing and saves zero calls. Append
  alone favors simple incremental maintenance. Complete replacement leaves
  nothing shared. In the tiny fragmented log, avoiding 49 aligned calls would
  require 3288 scans and 1967 slice shifts among other costs.

## Prior work and scope

The ingredients are familiar from editor piece tables, temporal validity
intervals, shared scans in multi-query processing, memoized deterministic
state transitions and incremental lexers that stop at state convergence.
This exercise combines them for a bounded queue of positional edits. It
makes no priority claim. Specialized associative summaries, a balanced
sequence tree or a small transition table can be better for other loads.
