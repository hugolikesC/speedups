# Coalesce queued reads between assignments

For a batch of historical reads on an unindexed event log, find the **intervals
that can still affect an answer**. Read overlapping intervals together. Skip
the gaps. A slot can be recycled many times without creating a permanent
identity table. Only requested slots enter the working dictionaries.

## Contract

`answers(bounded, rows, requests, initial, step, Work(), width=32)` yields one
answer per request, in caller order, including duplicates. A request
`(cut, slot)` asks for that integer slot after exactly the first `cut` rows,
with `0 <= cut <= len(rows)`. Every slot starts at `initial`. A row
`(slot, True, value)` replaces its entire state. A row `(slot, False, arg)`
sets it to `step(state, arg)`. The latter can be order-sensitive and lossy.
States including `None` are immutable. The callback is pure, deterministic
and total. Only reply values and their order are observable.

The log is frozen and randomly accessible. The request iterator supplies
already queued work in bounded batches. It must permit reading the next
batch of up to `width` requests before delivering its first answer. No
information from later batches is needed.

Reuse of a slot requires an explicit replacement. Deletion can replace with
the initial state. Moving an object needs a full assignment at the destination.
An implicit transfer or an update depending on another slot breaks the model.
No stable object ID, persistent per-slot index or generation number is needed.
For example, assigning 1 then 2 to slot 7 and requesting cuts 2, 1, 1 returns
2, 1, 1. Keeping only the newest value loses two observable answers.

Examples where the same interface applies include

- A warehouse viewer replaying bin recounts and quantity adjustments at order cutoffs.
- An animation editor sampling reused track slots after absolute poses and relative transforms.
- A trace viewer querying reusable worker slots after job starts and local state transitions.

## Algorithm and invariant

1. Handle a singleton directly. Probe each positive cut's immediately preceding
   row until the first miss. An all-assignment batch is answered without sorting.
   On failure discard tentative replies and count the probes.
2. Stable-sort request ordinals by cut. Walk backward from the largest cut
   M, activating reads at each cut **before** inspecting the preceding row.
   Keep one pending last ordinal per slot. On encountering its assignment at
   row i, record a span seeded by that value at cut i+1 and remove the slot.
   When nothing is pending, jump to the next read. Stop after at most
   floor(M/8) row visits. Pending and unseen reads for each slot share one
   fallback span from zero. For M below 8 use the forward sweep directly.
3. Spans were discovered in descending start order. Pop them in ascending
   order while replaying toward each requested cut. Advance the log once
   wherever any span is live. Jump over gaps. Save every answer by ordinal
   and retire its slot only at the span's final ordinal. Emit in input order.

All demands closed by an assignment have no intervening assignment to that
slot. Earlier unresolved demands for the same slot end strictly before the
closed span starts. Thus even a clipped search produces disjoint lifetimes
per slot. A fallback span applies all replacements in order. Each span starts
with the correct state, and ordinary forward transitions preserve it up to
every observed cut. Reverse stable order picks the last ordinal even for ties.

## Work and limits

For B requests with K distinct slots, each span accounts for at least one
read, so there are at most B spans. There are at most K simultaneous keys.
Extra space is O(B + K) references, including sorting, queued replies, seeds
borrowed from the log and active state cells. State payloads and retained
answers must be budgeted separately. No auxiliary space grows with the
universe of slots. Smaller batches can rescan the same ranges.

For a nonsingleton batch count guard probes P <= B, reverse visits R <=
floor(M/8), forward visits F <= M and actual callback calls C. With expected
constant-cost integer dictionary operations, total work is O(B log B + P +
R + F) plus C callback costs. Colliding keys can raise lookup cost to O(K).
The guard, sorting, scheduling and replay are part of each batch. There is
no index construction or maintenance between batches. Dictionary operations
count explicit keyed accesses, not internal comparisons or resizing.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory.
The demo uses 8,192 rows, 7,172 distinct slots and one batch of 32 reads
per case. Four slots are repeatedly assigned across 16 epochs. The other
7,168 occur once. All four methods compare complete reply lists. The checks
also compare against independent forward replay on all 1,024 five-row
suffixes over a four-record alphabet, and verify row and callback counters.

Each cell gives **row visits / transition calls**. Direct finds the preceding
assignment per request. Grouped finds it once at the earliest read per slot
then replays to that slot's last read. Sweep processes the prefix once for
requested slots only, retiring each at its last read. Bounded includes probes.

| Workload | Direct | Grouped | Sweep | Bounded |
|---|---:|---:|---:|---:|
| Four slots near end | 9344 / 144 | 1168 / 32 | 7940 / 932 | 520 / 32 |
| Four separated epochs | 3200 / 48 | 24976 / 728 | 7748 / 908 | 541 / 32 |
| One absent slot added in place of a read | 25153 / 143 | 17080 / 32 | 7940 / 932 | 8933 / 32 |
| Immediate one-off assignments | 32 / 0 | 32 / 0 | 7946 / 0 | 32 / 0 |
| One row after each assignment | 96 / 0 | 96 / 0 | 7947 / 0 | 97 / 0 |
| No assignments | 500992 / 7856 | 62624 / 996 | 7940 / 996 | 8933 / 996 |

For separated epochs, bounded uses 1 probe, 272 backward and 268 forward
visits. It performs 508 row-related dictionary operations, 96 planning and
reply dictionary operations and 115 sort comparisons here, with 16 spans
and at most 4 keyed entries at once. Direct uses 1,616 explicit slot
comparisons and no dictionaries. The demo reports these categories for
all methods. Sort comparisons may vary by Python implementation.

An absent slot can force a full prefix replay. In that case, compared to
sweep, bounded saves 900 transitions but adds 993 visits and 881 dictionary
operations. It pays off when those 900 transitions cost more than the
additional visits, dictionary work and span bookkeeping combined. With
no assignments, prefer sweep when the schema makes that known. The
one-row near miss also favors direct, since bounded adds scheduling and
saves no visits or transitions. The reverse budget limits wasted scans
against sweep, with no guaranteed win over direct. These are operation
counts, with no elapsed-time inference.

Related techniques include offline query sorting, sweep-line processing,
event replay from checkpoints, and backward liveness analysis for dead
stores. The combination here uses assignments as local restart points,
keeps completed spans when the search budget runs out and coalesces their
forward replay. No novelty claim is made.
