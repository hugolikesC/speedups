# Reuse whole sections of a changing pipeline

A repeated subgraph can have many outputs but just **one input value that
determines them all**. Cache that transfer across instances and requests.
On a hit, publish only the exits. Leave the private intermediate values at
their last computed input. A later miss can still update them incrementally.

The useful guarantee is about work skipped. At each individual node, the
sequence of arguments actually evaluated is a subsequence of the sequence
evaluated by ordinary change propagation. This holds over every prefix
starting at initialization, even with eviction. It does not bound elapsed time.

## Interface

Use Python 3.10 or newer. The graph stays fixed for one pipeline's lifetime.
Number the sources from zero. Register each operation once for sharing, then
add nodes in topological order with at least one earlier input. A fixed
source can represent a constant. Operations are pure, total functions of
ordered arguments. All data are exact built-in signed 64-bit integers.
No hidden state, mutation, observable callback order or object identity is
allowed. Different operation IDs are always treated as distinct.

```python
from experiment import Graph, Pipeline

g = Graph(2)
ops = [g.register(f) for f in (lambda x: x // 10, lambda x: x * x,
                               lambda x: min(x, 1000), lambda x: x + 1)]
for i in (0, 1):
    for op in ops:
        i = g.node(op, i)
    g.outputs += (i,)
g.outputs += (g.outputs[0],)
p = Pipeline(g, budget=10)
assert p.update(((0, 21), (1, 24))) == (5, 5, 5)
assert p.update(((1, 31),)) == (5, 10, 5)
```

Supply all sources initially. Each later batch is a sized sequence of
distinct source IDs paired with their new values. Apply a batch atomically
and return all requested values in declared order, including duplicates.
The caller already has the edits. Deriving them from dense snapshots would
add a source scan per request.

## Discovery and execution

1. A node consuming a raw source starts a region. A later node joins a
   region if all its operands belong to that region and it has room
   (default 64 nodes including the root). Otherwise it starts a new one.
   Every external edge therefore enters a new root. Region creation order
   is topological even when their steps were interleaved.
2. Assign local indices within each region. Intern the exact ordered body
   of operation IDs and local input indices together with the local exits
   needed by other regions or outputs. Root operation and external IDs can
   differ because every interior value is a function of the root result.
3. Schedule roots affected by actual value changes in a min-heap, with one
   pending flag per root. An unchanged root result stops there. Otherwise
   look up `(body ID, root result)`. A hit supplies the whole exit tuple.
   On a miss, lazily allocate a private snapshot if necessary and propagate
   changes from its last computed root. A mask of pending nodes, visited
   lowest bit first, settles all parents before any child. Publish only
   changed exits to dependent roots. Private snapshots and current public
   exits can legitimately refer to different inputs.

Induction on the local order gives the exact body result for any seed.
Table equality checks the entire key. The heap order and unchanged-exit
cutoff then give the same output as a full evaluation.

**Why the callback bound holds.** The reference calls each node initially
and once whenever its direct argument tuple differs from the preceding
request. Region roots do exactly that. Inside a region, consider the
subsequence of frames when its private snapshot is materialized. A node is
called initially on that subsequence and only if its arguments change
between snapshots. Charge each such invocation to the most recent reference
invocation of that same node. It has exactly the same arguments. The next
charge is strictly later, since a change of arguments requires at least
one intervening reference invocation. Thus even input-dependent work
inside deterministic callbacks can be omitted without introducing any new
argument evaluations over a prefix.

A single frame can still lose. For two copies of identity, parity and two
increments with a one-record cache, start at inputs `(0, 1)`, then set the
first to 1 and 3. A hit leaves its private parity at zero. The following
miss runs both increments while the reference already has parity one.
The respective frame counts are `8, 1, 4` and `8, 4, 2`.

## Evidence

```sh
python3 -B experiment.py
python3 -B check.py
```

The three synthetic streams have 48 independent source positions, plus a
shared viewport in layout. Stock reserves whole cartons week by week and
totals shortfall penalties. Palette maps a 6 by 8 image to false colors
and sums overlapping horizontal and vertical luminance differences. Layout
computes card heights and counts overflows, with four viewport changes that
can reach every card. All have 96 batches after initialization. They supply
136, 136 and 140 source edits respectively, about 3% of the available source
positions across batches. Each request returns the entire ordered result.

Counts below include the cold start. Direct walks each DAG once per frame.
Dirty propagates exact value changes with duplicate scheduling suppressed.
Stages adds an LRU keyed by operation and ordered arguments to Dirty.
Regions uses the same LRU policy for whole bodies. Numbers in headings
give cache budgets in logical fields.

| Application | Output fields | Direct calls | Dirty | Stages 192 | Stages 336 | Regions 192 | Stages 16384 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stock | 9,409 | 153,551 | 4,237 | 2,690 | 2,403 | 1,413 | 919 |
| Palette | 4,753 | 76,339 | 3,507 | 3,382 | 3,354 | 2,994 | 2,156 |
| Layout | 9,409 | 120,959 | 5,496 | 1,786 | 1,544 | 969 | 513 |

| Regions 192 | Cold calls | Later calls | Hits / lookups | Inserts / evictions | Peak cache fields |
|---|---:|---:|---:|---:|---:|
| Stock | 839 | 574 | 128 / 152 | 24 / 0 | 144 |
| Palette | 787 | 2,207 | 45 / 152 | 107 / 75 | 192 |
| Layout | 479 | 490 | 234 / 250 | 16 / 0 | 96 |

Stages 336 matches the **total value-slot bound** in these three examples.
It probes once per Dirty call. Its cold counts of 434, 693 and 270 are
lower than Regions in all three. Giving Stages ample memory reduces total
calls further, with 5,133, 12,507 and 2,918 peak cache fields respectively.
These are callback and bookkeeping counts. No elapsed speedup is inferred.

## Resources and costs

Setup scans the graph, builds local codes, interns equal structures and
records external uses. Expected construction time and space are linear in
sources, nodes, operand references and requested positions under ordinary
dictionary costs. Stock, palette and layout have 1,583 / 787 / 1,247 steps
and 1,966 / 1,142 / 1,678 operands. Partitioning yields 95 / 211 / 95
regions and 142 / 374 / 190 external watches. Each has one repeated body
shape. The favorable repeated structure is deliberate.

Charge one field per retained key or result component and two per LRU
record for recency links. Evict before admitting. At most `budget` such
fields persist, including records for disabled shapes. With S sources and
N steps, Dirty and Stages have S + N value slots. Regions additionally
requires at most one current seed and one extra slot per visible exit for
each nonsingleton region, here 48 seeds and 96 exits. Snapshots are allocated
only on misses. This model excludes Python object and allocator overhead.
Static metadata, masks and the queue remain bounded by graph size. The
engine keeps no frame history. The differential driver retains answers for
comparison, separately from the engine.

The executable reports setup sizes, final and maximum noncache value slots
(`active` and `bound`), peak cache fields and separate cold and update work.
`args` counts loaded argument values and `compare` counts scalar change
tests. `edge` counts external watch visits, `queue` counts heap push/pop
pairs and `mask` counts local successor-mask applications. `pack` counts
new exit fields gathered. `key` totals lookup-key fields across probes. Each
hit promotes a record and `put` and `evict` count updates. `pass` counts
body lookups declined. Heap operations cost logarithmic time in the number
of regions. Masks span at most 64 bits. Hashing and equality can depend on
key width and collisions. Output collection always costs one read per
returned field.

Break-even requires the cost of calls and scheduling saved to exceed extra
setup, snapshot handling, key construction and cache maintenance. Against
Dirty, stock saves 2,824 calls and 3,568 heap pairs while using 152 probes,
24 insertions and 768 local mask applications. A short run with cheap
callbacks can favor a fused direct loop.

## Failure modes and related techniques

Bodies shorter than three operations or too large to fit bypass caching.
After `max(8, 2 * floor(budget / record_charge))` consecutive misses for
a shape, Regions permanently bypasses that shape. The `open` control keeps
probing. A five-key cycle with room for four records makes 533 calls in
both modes, but the guard cuts probes from 41 to 8. If the same cold start
later settles to two keys, the guard misses that recovery and makes 533
calls against 245 for Open. With 41 unique seeds followed by a parity fold,
Stages 96 makes 95 calls against 574 for Regions 96. Reuse can begin inside
a region. A high hit rate alone cannot select the best granularity.

The design draws on familiar techniques. Spreadsheet recalculation and
incremental builds propagate changes and can stop at unchanged results.
Structural interning shares identical expressions. Ordinary memoization
stores results by arguments, often with LRU replacement. Here the shared
function is an automatically extracted body, and each instance keeps its
own potentially older snapshot for misses. A manually memoized domain
function can expose the same boundary. No claim of novelty or universal
acceleration is intended.
