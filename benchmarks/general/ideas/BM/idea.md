# Reusing an ordered scan across edits and threshold changes

An unchanged stretch of a program can accept a different incoming state.
Record which entry values the stretch actually distinguished, and which slots
it overwrote. Check that certificate once for a whole subtree. If a branch flips
in one subtree, recompute there and try the next subtree against the new state.
A reset can stop the propagation even when the incoming states still differ.

## Contract

`Editable(step, records, Counter())` takes an immutable tuple of immutable
records. `splice(pos, remove, insert, counter)` replaces a valid contiguous range
with a tuple. `query(initial, counter)` starts afresh from a fixed-width tuple
of plain integers. It returns the complete final state and a tuple of all
`(zero_based_position, value)` emissions in order. Each occurrence runs the same
deterministic, total callback `step(s, record)`, returning one immutable value
or `None` for no emission. Calls and edits are sequential.

All varying inputs except the record must pass through `s.read(i)`,
`s.ge(i, integer_threshold)` or `s.put(i, integer_value)`. Use canonical indices
from zero through width minus one. No alias indices, inspecting the recorder,
retained state references, side effects or hidden inputs. Position is attached
by the collector. A callback needing absolute position for its own decisions
must explicitly read and advance a state slot, which can reduce reuse.

## Certificate and proof

* A leaf records requirements on a slot only until the first local write to it.
  A read requires its exact value. A comparison against t restricts the value
  to at least t on success or at most t−1 on failure. Intersect all requirements
  for that slot. Keep the last value written to **every** written slot, even an
  assignment equal to the old value. Store emissions with leaf-local indices.
* For A followed by B, intersect A's requirements with B's except on slots
  written by A. Overlay B's writes on A's. The children must have been evaluated
  or validated consecutively on this execution. An arbitrary pair of summaries
  from unrelated executions cannot be composed this way.
* For a hit, check every required slot before writing anything. Apply only the
  patch, passing all other slots through. By induction on callback operations,
  a read or comparison sees either a certified entry or a deterministic earlier
  write. Even a dynamically chosen index or threshold is reproduced. Thus the
  same branches, writes and emissions follow. At a join, A guarantees the values
  that exempted B's requirements. The same argument proves the parent certificate.
* AVL splits and joins keep whole untouched subtrees, creating fresh uncached
  nodes at changed boundaries. Each occurrence belongs to exactly one leaf.
  No subtree can be independently mutated under a retained parent certificate.
  Collect emissions left to right, adding current left subtree sizes on right
  descents. Old returned tuples survive edits. No sorting, deduplication or
  probabilistic comparison is involved.

For example, starting at 1, adding 2 twice then multiplying by 3 gives 15.
Moving the multiply between the two identical additions gives 11. A multiset
key loses this distinction. Another trap is recording only *changed* slots.
Setting a slot to 7 on entry 7 would then incorrectly pass through 9 on reuse.

## Reproduction and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
The direct version scans a flat list with the same callback and untracked
state operations. The exact-read control uses the same tree and fallback,
requiring exact equality even for comparisons. The demo checks every complete
reply. The checks exercise both sides of guard boundaries, equal writes,
shifts, order, old replies, AVL invariants and 1,200 differential queries.

Each positive trial starts with 2,048 records. Six rounds each insert two
identical records, replace one, delete both, then change just the input.
The parameter cycles over three integers on every follow-up. A local threshold
crosses at a word advance sum of 33, a discount tier of 6 or a light reading of
46. Most comparisons elsewhere stay on one side. These are deliberately local
synthetic changes. The following totals cover the 24 follow-ups per row.

| Application | Direct calls | Exact-read calls | Interval calls | Emitted pairs | Slot tests | Patch writes | Combined entries |
|---|---:|---:|---:|---:|---:|---:|---:|
| Paragraph wrapping | 49,176 | 49,176 | 1,162 | 768 | 748 | 376 | 2,272 |
| Ordered invoice pricing | 49,176 | 49,174 | 938 | 1,536 | 335 | 196 | 1,068 |
| Lamp hysteresis | 49,176 | 49,176 | 1,459 | 1,540 | 574 | 186 | 1,401 |

All versions also execute 2,048 cold callbacks per trial. Each tree starts with
127 nodes storing 2,048 record references. Cold recording handles 7,456, 4,606
and 6,176 slot operations respectively. The 18 splices per trial cost 473 split
or join calls, 320 new nodes and 222 leaf record references. The list baseline
inserts 18 references and shifts 14,802 suffix positions. These are logical
counts, excluding allocator internals.

| Interval method, same order | Evaluation visits | Logged slot operations | New certificates | Output traversal visits | Final live guard and patch entries |
|---|---:|---:|---:|---:|---:|
| Wrapping | 484 | 4,197 | 295 | 3,172 | 693 |
| Pricing | 484 | 2,092 | 288 | 3,236 | 302 |
| Lighting | 506 | 4,381 | 314 | 3,236 | 411 |

The script separates setup, cold execution, edits, queries and an end-of-run
inventory. `ops` counts callback state operations, `logged` the subset tracked.
`combined` counts child dictionary entries consumed in joins. `entries` counts
resulting guard and patch entries, `saved` cached emissions. Collection prunes
empty subtrees but still materializes every output pair. Both methods copy the
initial and final state and produce the same immutable output tuple. Counters
have different units and do not give elapsed speedups.

## Limits and decision rule

With P leaves of at most 32 records and D state slots, a root hit checks and
writes at most D slots each. Misses add up to O(D) expected dictionary work per
visited node plus callbacks and tracking in missed leaves. Each query also
copies O(D) state and spends O(visited output nodes + emissions) collecting.
A splice creates O(log(P+1) + inserted length / 32 + 1) nodes and handles up to
two split pages plus the insertion. Releasing discarded nodes also costs their
retained entries and records. Space is O(records + P·(D+1) + cached output size)
for bounded-size slots. Fragmentation can leave one record per page. Large
integers, dense output or wide state can dominate.

Across all 25 wrapping queries, 48,014 callbacks were avoided. If extra tree,
tracking, validation, patch, collection and reclamation costs after crediting
flat-list maintenance total H, the average avoided callback must cost more
than H / 48,014 to break even. A one-shot scan pays setup without any reuse.

For the hard negative, every record updates x to record minus x. A different
entry propagates forever. All methods perform 49,152 follow-up callbacks.
After two consecutive recorded queries scanning at least 7/8 of the records
(including cold), the default policy bypasses recording for four queries.
It leaves certificates intact for future validation. On this negative it
bypassed 16 of 24 queries, reducing logged operations from 98,304 to 32,768
and tests from 3,048 to 1,016. Tree traversal still costs extra, and bypass
can miss a sudden return to locality. Prefer direct scans for known churn.

The ingredients are familiar from ropes and AVL joins, read-before-write
analysis, guarded specialization, memoization and self-adjusting computation.
The implementation combines them for position-shifting edits and exact ordered
outputs. It makes no novelty claim.
