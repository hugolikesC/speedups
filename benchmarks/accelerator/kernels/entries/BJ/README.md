# Bounded cache admission for recurring scans

A cycle of 17 distinct keys defeats a 16-entry least recently used cache
that admits every miss. Each new key displaces the next one needed. This
processor lets a resident spend a credit to refuse an incoming key.

## Admission rule

The source cache maps items to final values. A separate cache maps raw
scores to postprocessed values. Each has its own capacity C and uses the
same policy. Free slots fill immediately. Further distinct misses share
results in a temporary dictionary until the frame ends, so a scan cannot
evict a hit needed later in that frame.

On first overflow, put the residents in a circular queue with one trial
credit each. Each proposed admission visits one slot. A reference since
the last visit adds two credits, capped at three. A positive balance
pays one credit and the resident stays. A zero balance without a reference
loses the slot to the candidate, which starts with one credit. Both
survivors and new entries go to the back. The search for a victim stops
after that one visit.

There are at most C offers per frame. For M greater than C distinct
overflow keys, use every ceil(M/C)-th key in first occurrence order and
rotate the starting offset across frames. No slot can be visited twice
in one frame. An unreferenced resident is replaced within four visits
even if it has a pending reference. A single long scan cannot make four
visits to the same slot.

## When dependency recording can be skipped

Keep a count of residents with zero credit. If the count is zero, every
slot can pay for this frame. The same protection holds when every slot
has a pending reference. In either case **no overflow result can be
admitted**. The processor can evaluate those misses with direct field
reads and omit their dependency records. This follows from the visit
bound and requires no prediction of future hits. It transfers to other
runtimes where deciding admission before tracing avoids building metadata
that would immediately be discarded.

For results that might survive, record each distinct field actually read.
Apply all replacements first and invalidate the union of readers of
changed fields. If none of a key's observed values changed, determinism
preserves every decision and hence the entire read path. Re-evaluation
records a new path even if the result equals the old one. Eviction also
removes the reverse links. Raw score reuse is independent of the fields
because postprocessing is pure.

Only a fully resident frame of length at most C can supply a saved reply.
Reusing it requires equal ordered inputs and no invalidations. Otherwise
map all positions, including duplicates. Ranking uses the first maximum
for one winner, a stable heap selection for small k or stable full sorting.
At zero capacity both dictionaries are cleared every frame.

## Work and limits

For a fixed cycle of C + d distinct keys, with one request per frame,
0 < d <= C and no field changes, the first C keys remain resident. The
first d misses spend trial credits. Every later sweep references all C
before the next d offers. With C = 16 and twelve sweeps, the checks count
15, 28 and 208 source misses at periods 15, 17 and 32 respectively.
These counts exclude hashing, queue maintenance and output construction.

For n items, dictionary work is expected linear in n plus field changes
and dependency links traversed or maintained, assuming ordinary hash costs.
Each distinct missing item or raw score needs at most one evaluation in a
frame. Ranking adds up to O(n log n) work. With F fields, live storage
between frames includes two C-entry caches, O(C + F) other entries and
up to CF dependency links. Temporary storage can include O(n) entries
and up to F field names for each traced miss. Integer sizes also matter.

Credit can delay admission after a workload switch. The sampling stride
can miss useful keys, and cheap callbacks can cost less than maintaining
two indexes. Broad field changes can invalidate most of the source cache.

Run `check.py` to compare all four modes against direct evaluation and a
full position sort. It checks old replies, input isolation, capacity bounds,
changing read paths, cold sweeps, alternating scans and a working set change.
