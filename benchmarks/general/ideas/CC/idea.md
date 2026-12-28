# Coalescing queued Boolean updates without losing intermediate answers

A shared switch can invalidate many rules on every edit. Use the bits of a
word for **successive states of one queue**. Schedule a gate once if an
operand changed anywhere in the block. Even a gate that returns to its
starting value must propagate any intermediate pulse.

## Contract

`Circuit(inputs, gates).run(queue, mode)` consumes an already available
sequence of `(input_index, assigned_bit, watch_indices)`. Inputs are integer
bits. Gates follow inputs in topological order, each a triple of
`operator.and_`, `operator.or_` or `operator.xor` and two earlier indices.
All sequences stay fixed during use. Each reply is the previous input bit
and a tuple of all watched bits **after that edit**, in order with duplicates.
The return value is the tuple of all replies. The complete final state,
including unwatched gates, carries over to the next call.

No observer may inspect working storage or influence later assignments
inside a block. Flush at a feedback or side-effect boundary. This method
does not handle cycles, arbitrary arithmetic, or operators mixing bit
positions. It preserves answer order, with delivery deferred until replay.

## Implementation

* `direct` updates one input at a time. Only changed nodes notify their
  successors. A deduplicated min-heap of topological indices processes each
  affected gate at most once per edit and stops at unchanged results.
* `packed` takes up to 32 edits at once. Bit j of each word holds the state
  after edit j. For k edits, set T = 2^k. An effective flip at j XORs
  T − 2^j into that input's word. Before each assignment the last lane still
  holds the latest assigned bit, so even repeated no-ops get exact receipts.
* A plain 0 or 1 broadcasts its entering value. A word carries an extra bit T
  in the same state slot, distinguishing it even when the payload is 0 or 1.
  Bitwise gates cannot mix this tag into lower bits. Mask it off the result.
  Notify successors exactly when the low k bits differ from the broadcast
  entering bit. Read each watch from its own lane and commit only tagged
  nodes using the final lane. No full graph copy or clearing pass is needed.

For example, starting at x = 0 with a = x AND 1 and b = a XOR 1, assign
1 then 0. Watching (a, b) must yield (1, 0) then (0, 1). Keeping only the
last write or comparing only the final lane would erase the first pulse.
The suffix construction gives each input its exact history by induction
on edits. Topological order then gives the same property at every gate.

## Work bound and decision

Let G count gate evaluations, E visited outgoing references including
duplicates, and H peak heap length. Subscripts d and p denote scalar totals
and packed work on the same block. A node changes on some edit exactly
when at least one lane differs from its entering bit. Thus the packed
notifications and evaluated gates are the unions of the corresponding
scalar events by node. In particular,

    Gp ≤ Gd ≤ k Gp             Ep ≤ Ed ≤ k Ep
    0 ≤ Ed − Ep ≤ 2 (Gd − Gp)

For the second bound, a gate evaluated d positive times by the scalar
algorithm receives at most d visits per incoming edge. Packing retains one
visit on each active edge, saving at most d − 1 per edge. There are two
incoming edges. The bound includes repeated operands.

For each input s let r(s) count effective flips and f(s) its outgoing
references. The guard sums over just the inputs that flip.

    F = sum f(s)                 C = sum (r(s) − 1) f(s)

Packing reduces source-edge visits from F + C to F. **At least C/2 gate
evaluations and C edge visits disappear** if packed. Mode `guard` skips
blocks shorter than four and otherwise requires both C ≥ k + W and C ≥ F,
where W counts every requested bit including duplicates. This second test
guarantees at least half the input-edge visits disappear on accepted blocks.
The guard reads only the block, current source values and degrees. A rejected
block of at least four edits still pays the probe pass. The threshold has
no clock calibration.

For V nodes and A gates, common construction initializes V slots and
adjacency lists, evaluates A gates and inserts 2A references. Time and space
are O(V + A). Both modes pay for k receipts and W output bits. Each gate
incurs one heap push and pop. Packed processing costs
O(k + W + Ep + Gp log(2 + Hp)) with fixed width. Each packed heap frontier
is the union of scalar frontiers at the same topological cut, so Hp is at
most the sum of the scalar peaks. It can be k times one scalar peak.
Beyond graph storage and output, scratch is O(k + Hp + U) for U tagged
nodes. The guard makes k dictionary probes with at most k retained keys
and O(k) expected work, O(k²) worst case for collisions, capped at k = 32.

Break-even requires saved scalar gate, notification and edge work plus
the difference in heap costs to cover the guard, receipt storage and replay,
suffix masks, wider gate operations, tagged writes, final commits and
watch decoding. The counters report these quantities separately. Heap
comparisons, allocation costs and wall time are not measured. Gains in
one count alone cannot establish an elapsed-time gain.

## Reproduction and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with Python 3.10 or later. Each mode starts fresh. Full recomputation
checks all receipts, ordered watches and final nodes. The separate check
also enumerates 6,912 circuit and queue pairs, derives work counts from
node histories, and exercises partial blocks and saved answers.

The first five synthetic queues visit all 64 settings of six switches in
Gray-code order. The form reports conditional field errors, with a larger
variant editing six of 48 sections. The monochrome compositor toggles
layers and reads two pixels or an entire frame. The transit model asks
which destinations remain reachable over eight stages as lines change.

A is common setup gate evaluations. G / E excludes setup. Peak shows
direct / forced packed heap sizes. U counts forced packed commits.
The last column gives blocks accepted by the guard. In these rows it
selects all packed or all direct, plus one probe per edit in either case.

| Case | Edits | W | A | Direct G / E | Forced G / E | Peak | U | Accepted |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| local | 64 | 128 | 1535 | 2082 / 2816 | 390 / 540 | 16 / 96 | 362 | 2 |
| form | 64 | 128 | 191 | 2074 / 2808 | 382 / 532 | 16 / 96 | 354 | 2 |
| overlay | 64 | 128 | 704 | 9084 / 9084 | 1290 / 1480 | 64 / 384 | 852 | 2 |
| full-frame | 64 | 4096 | 704 | 9084 / 9084 | 1290 / 1480 | 64 / 384 | 852 | 0 |
| transit | 64 | 128 | 192 | 3046 / 3306 | 342 / 540 | 23 / 128 | 242 | 2 |
| hidden | 64 | 64 | 191 | 64 / 64 | 64 / 64 | 1 / 32 | 64 | 0 |
| no-op | 64 | 64 | 191 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 |
| separate | 64 | 64 | 64 | 64 / 64 | 64 / 64 | 1 / 32 | 128 | 0 |
| shared-tail | 64 | 64 | 127 | 4480 / 4544 | 192 / 318 | 64 / 64 | 256 | 0 |
| mixed | 32 | 32 | 1027 | 1117 / 1117 | 1027 / 1027 | 1024 / 1027 | 1029 | 0 |
| indirect | 32 | 32 | 1028 | 1118 / 1118 | 1028 / 1028 | 1024 / 1024 | 1030 | 1 |

For example, guarded transit uses 64 dictionary probes, 64 updates, 12
distinct entries across two blocks, 64 receipt replays, 64 suffix flips,
342 packed gate operations, 242 commits and 128 watch extractions. A dense
packed sweep of every gate would evaluate 384 gates on transit and 382 on
the small form. It could avoid the heap. On the larger form it would
evaluate 3,070 gates, compared with 390 scheduled here.

### Stress cases and limits

* Hidden fields and separate edits share no gate work. Forced packing
  expands the heap peak from 1 to 32. The guard declines both and also
  declines idempotent synchronization, where probing alone adds work.
* Whole-frame observation raises extraction demand to 4,096. The guard
  declines. It also misses a shared downstream parity calculation when
  64 distinct inputs change once each. The latter leaves 4,480 scalar
  evaluations instead of the possible 192 packed evaluations.
* In `mixed`, 31 flips feeding three gates save 90 edge visits, enough to
  clear the edit-and-output threshold of 64. A single unrelated switch
  touches 1,024 gates. Requiring C ≥ F rejects this case because F is
  1,027. In `indirect`, inserting one gate before the same broad fan-out
  hides it from this test. F falls to 4, the guard accepts and 1,030
  commits buy just 90 fewer evaluations. The guarantee covers source edges
  only. Use direct replay for known sparse or latency-sensitive streams.

### Prior work

The ingredients are familiar from bit-parallel logic simulation, packing
independent Boolean evaluations into machine words, and event-driven
incremental recomputation. Here the bits describe successive states of one
edit stream, with a source-degree test for deciding when to combine them.
No novelty claim is implied.
