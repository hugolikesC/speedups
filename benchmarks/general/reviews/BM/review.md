# Transfer review of learned field projections

**Verdict — a useful niche optimization.** The tested wrapper saves expensive
work when a few short access paths expose repeating values. On a new application,
four encodings of the same output stream produced either 16 or 384 full scans.
A small caller-supplied key matched the best result on all four. I found no
incorrect reply under the stated fixed-width, deterministic contract.

## Independent application and controls

A design tool selects one of four RGB swatches by phase modulo four, then
finds the closest of 48 palette colors by squared distance, breaking ties by
earliest index. Inactive swatches vary. Each of 384 records carries a repeated,
nonmonotonic label. The output includes every label, distance and winner in
original order. Each case starts with empty caches. The table counts complete
palette scans, each visiting all 48 candidates.

| Case | Direct | Flat projections under review | First-read tree | RGB key |
|---|---:|---:|---:|---:|
| Two active layers, 16 colors | 384 | 16 | 16 | 16 |
| Four active layers, same colors | 384 | 384 | 16 | 16 |
| Two layers, reread RGB per candidate | 384 | 384 | 16 | 16 |
| Two layers, unique frame numbers | 384 | 384 | 384 | 16 |
| One layer, 33 cyclic colors | 384 | 129 | 129 | 33 |
| Two layers, 384 distinct colors | 384 | 384 | 384 | 384 |
| Four layers, 192 consecutive pairs | 384 | 192 | 192 | 192 |

The first four complete output tuples are asserted equal to each other.
The direct version normally hoists the three color loads. The reread case
deliberately moves them into the loop for both generic wrappers and direct
execution. The independent specialist extracts the selected triple once,
uses it as a 64-entry FIFO key and passes that same triple to the scan.
It requires knowledge that only the color matters.

**Counterexample to broad reuse.** Change the phases 0, 1, 0, 1, … to
0, 1, 4, 5, … without changing any other field. Both sequences select the
same two layers. Both learned methods distinguish the raw phases and lose
every hit in the latter sequence. Even unlimited trace capacity would miss.
The RGB key retains 16 results. In a separate failure, 33 cyclic keys fit
easily but 32 initial misses trigger 96 direct calls in both wrappers.

## Improvement and proof

`Prefix` records the first observation of each distinct column. It canonicalizes
negative indices, then stores the next column at a tree node and branches on
the observed integer value. A leaf holds the immutable answer. Equal prior
observations force the same deterministic operations up to the next new read
or return. Rereads have known values. This proves both the next column and the
leaf answer, even when the callback computes its indices dynamically.
It requires equal-width tuples of plain integers, valid integer indexing only,
fixed external data, pure sequential execution and immutable results.

The tree keeps the same 64-result budget and 32-miss / 96-call pause. It limits
a trace to eight distinct columns. A miss forwards every read and remembers at
most nine distinct columns before rejecting the trace. A FIFO stores value
sequences. Removal retraces a sequence and prunes empty ancestors. At most
8 × 64 internal dictionaries and 64 leaves survive. Lookup, insertion and
eviction each take at most eight expected constant-cost dictionary operations
of each kind, assuming ordinary integer keys. Tracking also scales with all
callback reads. Equal result limits permit very different memory costs.

On four active layers the tree visited 768 of the direct 18,432 candidates.
It removed the two-path eviction problem. Simply permitting four flat paths
would also fit these 16 keys, with more projections to try. Deduplicating
rereads alone could handle the loop case. The experiment establishes a benefit
over the supplied policy and does not establish that a tree is necessary.
The idea uses familiar decision trees, selective memoization and FIFO eviction.

## Costs paid

The same 48 palette entries and synthetic input rows are prepared for all
methods. Direct execution has no cache setup. Flat and RGB each start with
one ordered mapping. The tree starts with an empty root and a deque. Every
method assembles 384 labeled pairs. The following counts include cold discovery
and exclude the common label read. A flat probe hashes a projected tuple, an
RGB probe hashes a triple and a tree probe checks one integer edge.

| Four active layers | Input field loads | Lookup probes | Forwarded reads | Stores | Evicted results | Retained results |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 1,536 | 0 | 0 | 0 | 0 | 0 |
| Flat | 2,676 | 189 | 384 | 96 | 94 | 2 |
| Tree | 1,563 | 1,499 | 64 | 16 | 0 | 16 |
| RGB | 1,536 | 384 | 0 | 16 | 0 | 16 |

Flat built 96 projections, performed 96 store-path lookups, reread 384
fields for insertion, dropped 94 tables and bypassed 288 calls. The tree
tracked 64 reads, copied 128 index or value references, built 37 internal
dictionaries, made 64 insertion lookups, added 52 edges and retained 64 FIFO
values. Forwarded reads are included in input loads. In the pair case the
tree additionally used 512 eviction lookups, deleted 384 edges and pruned
256 internal dictionaries. The script lists individual counters per case.

A tree win over direct execution on four layers requires the cost of 368
omitted scans to exceed all dispatch, discovery and maintenance overhead.
The two-layer case saves no scans over flat and raises lookup probes from
581 to 1,501. On unique colors, both learned methods add work without saving
a candidate. Prefer direct execution for one-shot or cheap computations,
and prefer the semantic key when available. These are work counts only.

## Verification

Run `python3 -B independent.py` for the standalone controls and tree. For the
full comparison put the reviewed directory on `PYTHONPATH` and run
`python3 -B -c 'from independent import run; from experiment import Reuse; run(Reuse)'`.
Only the inspected wrapper is used. Checks include variable-depth reads,
negative aliases, duplicate indices, None and empty tuple results, eight and
nine distinct reads, repeated evictions, and saved replies after later calls
and cache destruction. Tests use bounded synthetic inputs.
