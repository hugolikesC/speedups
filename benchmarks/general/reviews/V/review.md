# Stable rankings expose the limit of incremental layers

**Verdict.** This transfer loses to maintaining an ordered list. The useful
generalization is narrower. Grouping sibling operations that share inputs and
a comparison halved gate evaluations and reverse visits in every trace. It
left the same number of intermediate values to check and write. I would use
this improvement inside an existing fixed pipeline, and use the list method
for these rankings.

## Contract and competing algorithms

Each job supplies a fresh immutable tuple of integer keys for the same
power-of-two number of records. Slot `i` holds `score * n + i`. Ascending key
order breaks ties by original position, including for negative scores. The
complete answer is the ordered tuple of keys, so a score change is observable
even if ranks stay the same. Encoding is common input preparation. Width,
wiring and semantics are fixed for an engine's lifetime. Create a new engine
on a version change. No edit locations are supplied.

- **Sort** uses Python's stable sort on each snapshot.
- **Move** keeps the last sorted list. It locates each old key by binary
  search, tests its neighbor in the direction of the change and, if needed,
  searches only that side and rotates a slice. Unique slot residues prevent
  collisions during simultaneous edits. Each rotation restores sorted order.
  At one eighth changed slots it switches to a fresh sort. That threshold is
  a fixed heuristic.
- **Scalar** applies the lazy layer method to a bitonic sorting network. It
  caches each row, builds reverse lists on the first partial update reaching
  a layer, deduplicates consumers and propagates changed values only. An
  entirely changed row triggers a direct suffix sweep.
- **Pair** replaces the two scalar min and max gates by one comparison that
  writes both ordered results. The network generator knows the pairing.
  Since each layer partitions its inputs, a single owner index per input
  replaces a list of consumers. The same two output positions are checked
  individually. Both scalar gates always receive the same edit notification,
  so this grouping preserves every row and saves one comparison per pair.

The improvement also applies to pure operators returning several projections
of a shared calculation when they always run together. It requires an exact
joint operator and known dependencies. Discovering arbitrary equivalent code
is outside this method. Bitonic networks, binary insertion, dependency
propagation and sharing common calculations are established techniques.

## Deterministic comparison

Run `python3 -B independent.py` here with CPython 3.10+. Each row covers
128 records, one cold job and 32 changed jobs. The first three cases each
edit just one source slot per job. Seeds are 17011, 17021, 17027 and 17033
in table order. The table counts **ordering comparisons**, including setup
of the first ordered result.

| Change | Sort | Move | Scalar | Pair |
|---|---:|---:|---:|---:|
| Increment within rank | 24,321 | 1,025 | 5,376 | 2,688 |
| Reassign among 16 tied scores | 24,110 | 1,227 | 21,748 | 10,874 |
| Promote minimum to maximum | 24,247 | 1,244 | 50,816 | 25,408 |
| Change every score | 24,172 | 24,172 | 118,272 | 59,136 |

Comparisons inside built-in sorting were counted by wrapping keys. Their
counts can depend on the Python implementation. The wrapper is solely for
counting. Work units below are separate from ordering comparisons.

| Change | Move placements and slice copies | Pair row writes | Pair reverse visits | Pair queued gates | Output equality tests, either network |
|---|---:|---:|---:|---:|---:|
| Within rank | 160 | 4,480 | 896 | 896 | 1,792 |
| Tied scores | 2,998 | 15,580 | 10,577 | 9,082 | 18,164 |
| Minimum to maximum | 8,288 | 35,794 | 28,146 | 23,616 | 47,232 |
| Every score | 4,224 | 118,272 | 0 | 0 | 0 |

Both networks write the same number of slots. Scalar traverses twice as many
reverse entries and queues twice as many gates as Pair. Each visit reads a
flag, and each queued gate
costs a list append and two flag writes. Each gate reads two operands.
The program also counts changed indices pushed to the next layer. Move
counts both the temporary slice and its destination, plus each replacement.
Built-in sorting is charged the number of keys submitted, comparisons and
one final placement per key. Internal sort moves, allocation costs and
reference management are unmeasured. The experiment uses no performance clock.

## Discovery, setup and limits

All three incremental methods do 4,096 source comparisons per trace, collect
32 or 4,096 edit indices and hold one source and answer. Every method
publishes 4,224 tuple slots. Move holds an extra 128 list positions. Both
networks scan 128 positions in each of 28 layers during plan construction
and initialize 3,584 retained row slots. Scalar builds 3,584 instructions
and Pair builds 1,792. Their cold gate counts equal those instruction counts.

Every layer preserves the multiset of keys. A genuine score edit changes
that multiset, so equality can never stop the entire update. In all three
sparse traces the first edit reaches every layer. Scalar builds 3,584
buckets, 7,168 reverse entries and 3,584 flags. Pair initializes and fills
3,584 owner slots and initializes 1,792 flags. Dense traces skip all reverse
setup. Sparse setup is linear in the network size and survives until the
engine is released.

Against Sort on within-rank edits, Pair saves 21,633 ordering comparisons.
To pay off, those savings must cover discovery, planning, indexing, gate
dispatch, intermediate storage and updates. Against Move it already spends
1,663 extra comparisons and 4,320 extra logical writes in that favorable
case. On minimum-to-maximum edits it exceeds even Sort's comparison count.
A single changed source is insufficient evidence of cheap propagation.

The replay checks all ordered keys and saved replies after engine release.
It also exercises all 256 binary score vectors of width eight, mixed sparse
and dense batches with negative scores (seed 17041), repeats and reversions.
