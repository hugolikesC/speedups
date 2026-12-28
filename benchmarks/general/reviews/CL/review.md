# Editable scans in print preflight

**This is a niche optimization with substantial reuse on local edits.**
An editable tree avoided 24,544 of 25,984 record evaluations in the local
trial. Alternating two threshold ranges defeated every cached page even
without edits. Keeping two whole-scan certificates recovered that case.
Changing thresholds across new boundaries or editing on most switches
defeated both approaches. These counts alone cannot establish elapsed gains.

## Transfer and comparison

A sheet has an opening marker, 30 integer ink readings from 0 to 100
and a closing marker. Reset the excess count on opening. Count readings
strictly above a query limit and emit the count at the closing position.
Return the final limit and count together with **all** ordered position
and count pairs. The callback uses only the reviewed state operations.
Every limit changes. The initial document has 32 sheets.

Each row below includes all 25 queries from cold. Direct counts record
visits in an independent loop. The next three columns count callback
evaluations. Flat two rescans the entire document on a certificate miss.
Tree two wraps the original adaptive tree. The index column counts table
lookups and also gives the number of output pairs each method returns.

| Input | Direct | Original tree | Flat two | Tree two | Index |
|---|---:|---:|---:|---:|---:|
| Steady band | 25,600 | 1,024 | 1,024 | 1,024 | 800 |
| Local edits | 25,984 | 1,440 | 20,864 | 1,440 | 812 |
| Alternate bands | 25,600 | 25,600 | 2,048 | 2,048 | 800 |
| Alternate with edits | 25,984 | 25,984 | 25,984 | 25,984 | 812 |
| Sweep | 25,600 | 25,600 | 25,600 | 25,600 | 800 |

The steady trial sweeps 18 through 42 inside a gap. Local edits add a
single crossing at 30. Alternation interleaves 18–30 with 61–72, changing
the classification of the middle band on every sheet. The adverse sweep
puts every reading from 0 through 29 on each sheet, then tries limits
0 through 24. Each edited trial has six cycles of inserting a duplicate
sheet, replacing a reading on the original, deleting the duplicate and
changing just the limit. The other trials have no edits.

**Competing index.** For this application a per-sheet histogram converted
to strict suffix totals answers every legal limit exactly. Each build
initializes 101 cells, increments 30 bins and executes 101 suffix updates.
Setup reads 1,024 record references and builds 32 tables. The edited trials
each add 12 builds, 198 record writes and 198 shifted sheet references.
There are at most 33 live sheets of 101 cells plus the underlying records.
The direct loop makes 24,000 or 24,360 reading comparisons. The index
avoids repeated scans even during the sweep, at the cost of a bounded
reading domain and knowledge of sheet boundaries and counting semantics.
It supports the edits tested here. It cannot replace an arbitrary ordered
callback.

**Tree overhead.** Tree setup uses 63 nodes and 1,024 record references.
Edits add 379 split/join calls, 287 node creations and 540 leaf references,
versus 6,336 shifted and 198 incoming references for a flat list. The
original local trial logs 3,238 slot operations, visits 389 evaluation
nodes, tests 169 guards, applies 150 patch writes, combines 770 entries,
creates 239 certificates with 508 entries and visits 1,761 output nodes.
Those costs must fit within the value of the 24,544 skipped evaluations
after accounting for different list maintenance. A cheap count and an
available histogram make a generic speedup particularly uncertain.

## Improvement and failure modes

Keep the last two recorded root certificates and their immutable ordered
output tuples. Probe newest first. On a hit apply the stored writes to a
fresh copy of the **current** input state, preserving every untouched slot.
The same entry conditions imply the same control flow and emissions.
The reviewed tree replaces its certificate objects on recomputation,
so old proofs remain valid for the same document. Every splice clears
both entries. Never install a reply from an adaptive bypass because its
root may still describe a different query. The wrapper depends on these
implementation details. The standalone version builds its own proofs
from a flat scan.

In the alternating trial the tree alone performs 16 bypasses, 504 tests
and 18,158 logged slot operations. Tree two stores two snapshots, makes
36 additional guard checks, applies 23 snapshot patches and shares 736
already positioned pairs. Its underlying tree logs 3,964 operations,
makes 63 tests, combines 248 entries and visits 126 output nodes. Even
in the steady trial, sharing the tuple cuts collection visits from 1,575
to 63. Consumers still have to process the returned data.

Extra retained space is O(state width + output size) for bounded values
with at most two snapshots. Discarding a snapshot can release that much
storage. On the sweep the wrapper adds 47 failed checks, nine stores
and seven evictions with no saved calls. Frequent edits invalidate the
snapshots. Prefer the flat variant for a fixed document with a few
recurring regimes, the tree for local edits, and direct execution or
a domain index when new decisions propagate across the entire input.

## Reproduction

Run `python3 -B independent.py` for standalone checks. Add the reviewed
`experiment.py` path as the sole argument to also test the unmodified tree
and its wrapper. The script checks full equality against both independent
baselines and rechecks all saved replies after destruction. Extra checks
cover equal writes, pass-through slots, stale proofs after bypass, empty
documents, duplicate emissions and reinsertion. No output mismatch was
observed. Counts exclude allocator internals and test assertions.
