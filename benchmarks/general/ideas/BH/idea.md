# Skip unobservable work in ordered updates

Consider a quote sheet that publishes a new price, computes tax and freight on
the preceding price, and tracks the lowest price to date. Every price may feed
the minimum. Only the last tax and freight columns survive. A whole-stage
shortcut misses this saving. We can decide which individual column formulas
to run using only slot indices, before touching a row.

## Contract

`direct(initial, program)` and `demand(initial, program, patience=8)` return
`(final_tuple, work)`. The entire tuple is observable by value. Inputs are a
tuple of immutable slot values and a list or tuple of stages. Each stage is a
tuple of `(destination, sources, compute)` assignments with valid zero-based
slot indices. Sources are an ordered tuple and may repeat. Each callback gets
the current zero-based **stage position** and the tuple of its source values
from the snapshot immediately before that stage. Writes commit in order,
last writer wins. Separate sequential updates need separate stages.

Callbacks must be pure, deterministic and total on allowed values. Only their
arguments and immutable constants can influence their answers. A conditional
write that might leave its destination alone must take the old value as an
explicit input and return it on that branch. Logging, exceptions, observable
identity, mutable aliases, and intermediate displays fall outside the contract.
The planner reads existing descriptors. Inferring dependencies from arbitrary
code would be a separate problem.

## Why the validator works

Start with every output slot demanded. For each stage in reverse, keep two
masks. The first holds still-unresolved outputs. Scan assignments right to
left. Retain just the first writer encountered for each unresolved output,
remove that output and accumulate the writer's sources in the second mask.
If the first mask empties, stop scanning this stage. The input demand is the
union of the two masks. Mixing sources into the first mask during the scan
would confuse a snapshot read with a same-stage dependency.

Two entering states agreeing on that union give equal demanded outputs.
An unwritten slot passes through unchanged, and each retained writer sees
identical arguments. Earlier shadowed writes cannot affect any reader in
this stage. Induction gives the entire final tuple. An empty input demand
certifies that the entire preceding program can be skipped, even uninspected.

Replay retained occurrences in forward order with their original positions
in the current program. Deduplicating equal occurrences or renumbering the
survivors is unsafe. For example, assign `index + 2`, add one, double, then
add one again. The result is 7. Inserting a dead assignment at the front
makes it 9. Swapping the final two stages then gives 10. Rebuild on every
call, including after edits. No stale positions or cached values survive.

## Cost and decision rule

For K slots, let B be the number of machine digits in a K-bit integer.
Planning costs O(B × (1 + scans + tests + links) + retained) for mask setup,
backward stage visits, tested destinations, source visits and reversing the
selected lists. The plan holds one position and list per selected stage
(`groups`) and one reference per kept assignment (`retained`), plus O(B)
mask space. Counts summed across versions are cumulative, not peak storage.

Both evaluators copy K input and K output references, stage one temporary
result and store it once per call, and gather one argument per forward
`read`. Their forward cost is O(K + stages + calls + reads) plus actual
callback work. Temporary space includes the largest pending stage, source
tuple and live values. Both use the same descriptors and edits. There is
no index construction or cache maintenance. Building descriptors from scratch
would take one record per stage and assignment plus the source references.

Use the planner when the skipped callbacks, argument gathering and commits
cost more than mask scans, plan storage, disposal and replay overhead.
Cheap scalar copies can lose even with many skips. After eight consecutive
stages where every assignment survives and demand stays unchanged, the
default guard executes the remaining prefix directly. This limits wasted
work on a dense chain. It gives no fixed bound on a single wide stage or on
chains whose masks keep changing. Set `patience=None` for a full scan.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory.
Each application compares the complete outputs on the original program,
then after a duplicate insertion, a three-stage deletion and a final swap.
Counts below sum those four versions. Fractions give planned over direct.
The three scan columns are extra work absent from direct evaluation.

| Application | Calls | Forward reads | Stage commits | Scans | Tests | Links |
|---|---:|---:|---:|---:|---:|---:|
| Tile painting | 117/1524 | 69/1017 | 47/381 | 47 | 180 | 69 |
| Quote columns | 514/1012 | 1024/1771 | 253/253 | 253 | 1012 | 1024 |
| Document revisions | 43/381 | 47/473 | 43/381 | 381 | 381 | 47 |

Painting skips 334 stages without inspecting them and computes 7,488 of
97,536 ink pixels. The sheet evaluates 24,672 of 48,576 row formulas while
retaining every stage. Document edits include imports, substitutions, trimming
and appends. Their costs differ. Callback ratios do not imply time ratios.

A dense 96-stage chain saves zero of 192 calls and adds 8 scans, 16 tests,
32 links and 16 retained references. A reset just before the last eight
stages defeats the guard. It still runs 192 calls, while an unguarded scan
finds the reset on visit nine and needs only 18 calls. The separate checker
uses a destination-indexed snapshot interpreter and covers all 7,381 programs
of length zero through four over nine stages, plus explicit adverse cases.

This draws on compiler live-variable analysis, dead-store elimination,
backward slicing, database projection pruning and opaque-layer culling.
The experiment combines these known ideas for explicit ordered snapshots.
