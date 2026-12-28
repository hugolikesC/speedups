# Reusing immutable results across changing jobs

A job maps a pure function over an ordered tuple of immutable pages.
Keep one completed job. After a page mismatch, skip ahead B positions.
After a match, check in both directions to recover the entire unchanged
run. This limits discovery work on unrelated jobs while finding even a
long run that starts inside a skipped gap.

## Contract

Use `Reuse(build, stride=16).run(plan, pages)` repeatedly on one instance.
The answer must equal `tuple(build(plan, i, p) for i, p in enumerate(pages))`.
Results are deeply immutable and may be shared. The function is fixed,
total and independent of other positions. Include all shared dependencies
in the immutable plan, including length if it matters. Calls are sequential.
Side effects, mutable buffers, and consumers requiring fresh identities
invalidate this contract.

The objects themselves are version handles. A changed dependency requires a
new object. Live references make identity exact without hashes or recycled
numeric IDs. A separately allocated equal page can miss safely. Reordering
preserves a hit only at a position with the same page. The first job and any
new plan use the direct implementation. An identical plan and page tuple
return the prior answer immediately.

## Discovery and bounds

For distinct tuples with the same plan, compare the common prefix of length
m by position. The first probe rotates within the first B positions. A
failure moves the next probe B places ahead. A success expands left up to
the previous known failure and right to the next failure or end. Resume B
places after that failure. Only explicitly matched positions get old
results. Assemble all other positions in order, including any new suffix.
A complete match of equal lengths shares the entire answer tuple.

No position is probed twice. The first and last unchecked gaps and every
interior unchecked gap have length below B. Every unchanged run of length
at least B is therefore found in full. Let H be matched positions, R
discovered runs, and g = ceil(m/B).

- Forward failures are at least B apart. Each run adds at most one
  backward failure. Run discovery points are also at least B apart.
  Thus R <= g and probes <= min(m, H + g + R).
- With no hits there are at most g probes, even on the first unrelated
  job after a long warm phase. There are never extra build calls relative
  to direct computation. No speculative result is discarded.
- At most m - floor(m/B) reusable positions can be missed, all in runs
  shorter than B. For a deterministic search with only same-position
  equality queries, even an all-miss input requires at least floor(m/B)
  probes to guarantee finding every length-B run. Each disjoint B-block
  needs a query or it could be entirely unchanged without detection.

## Cost and replay

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory
on CPython 3.10+. The demonstration compares every full output with direct
execution. B=1 checks every comparable position. The separate check covers
42,987 small mask, stride and phase combinations plus context replacement,
equal copies, interleaving, resizing, reordering and saved answers.

Each job has 96 pages. Counts below include first use and apply separately
to each kernel. Pairs show B=1 / B=16. Slots count references emitted into
new answer tuples. Direct emits one per call and keeps no cache.

| Trace | Jobs | Direct calls | Cached calls | Probes | Runs | Cached slots | Saves |
|---|---:|---:|---:|---:|---:|---:|---:|
| Switch | 32 | 3072 | 1088 / 1088 | 2112 / 1280 | 22 / 22 | 1728 | 24 |
| Repack | 17 | 1632 | 96 / 96 | 1536 / 1536 | 16 / 16 | 96 | 17 |
| Cold | 17 | 1632 | 1632 / 1632 | 1536 / 96 | 0 / 0 | 1632 | 17 |
| Aligned | 17 | 1632 | 192 / 1632 | 1536 / 96 | 110 / 0 | 1632 | 17 |

Switch starts cold, repeats the root four times, repacks unchanged pages
four times, replaces everything eight times, repeats four times, edits
eight 16-page spans in successive jobs, changes the plan, then repacks
twice. The initial 96 builds and 96 builds for the plan change are charged.
Each kernel visits every input element exactly once per call.

| Switch kernel | Direct visits | Visits at either stride |
|---|---:|---:|
| Paragraph wrapping, words | 73728 | 26112 |
| Tile histograms, samples | 196608 | 69632 |
| Calendar merging, intervals | 61440 | 21760 |

Both caches check predecessor availability once per job. Switch adds 31
plan and 30 root identity tests, each other trace adds 16 of each. Each
save replaces a triple of references. Runs require at most g temporary
pairs. Mixed answers read one old result per emitted slot beyond the
build count. Between jobs the cache pins one plan, one input tuple and
one output tuple with their complete reachable data. Old and new versions
can coexist during a call. Releasing them can cost work proportional to
their contents. Input snapshots are supplied equally to all methods.
The four traces create 992, 96, 1632 and 192 fresh pages respectively.

The shortcut pays when avoided builds and tuple construction outweigh
identity tests, run bookkeeping, mixed assembly and retention costs.
Cold has only overhead. Aligned changes exactly the six rotating probes
per transition, hiding 90 unchanged positions each time. Choose B=1 for
expensive scattered reuse. Choose direct for cheap callbacks, little
sharing, or unacceptable retention. These are work counts without a
wall-time guarantee.

Memoization, structural sharing, identity checks in incremental rendering
and seed-and-extend matching are established techniques. This experiment
combines them with a bounded gap after failure and backward recovery.
