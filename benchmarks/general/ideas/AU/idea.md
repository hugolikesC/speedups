# Shared jumps through a repeating input

Build one index of a small deterministic action rule. Every client can enter
at a different state and stop after a different number of actions. A query
that reaches a cycle needs one division with remainder, a few table reads and
arithmetic, plus the work to deliver its output. The index has no entries
keyed by client or run length.

## Contract

`Runs(S, step).run(s, n, total=0)` returns the exact final state, updated
integer total and one flat `bytes` string, in that order. S is positive,
0 ≤ s < S and n is a nonnegative integer. One action calls the pure,
constant rule `step(s) -> (next_state, signed_increment, label_bytes)`,
adds the increment and appends the label in order. All S states must be
legal to evaluate, including unused ones. Outputs must fit in memory.
Clients call sequentially, with a separate index for each distinct rule
and input. Discard the index when either changes.

The state must encode every fact that changes future actions, including
input phase. A client-specific total can be arbitrarily large because the
rule never reads it. For example, a rule that emits a bell when the total
crosses 10 would give different output from 8 and 9 for a +1 step.
It needs extra control state. Skipping observable callback effects is invalid.

```python
from experiment import Runs, layout, scan

lines = Runs(125, layout)
assert lines.run(0, 4, 10) == (116, 11, bytes([18]))
matches = Runs(24, scan)
assert matches.run(0, 8 * 10**20) == (2, 2 * 10**20, b"")
```

## How the jump works

1. Decode one outgoing edge per state. Peel zero-indegree states to expose
   disjoint cycles. The reversed peeled edges form trees rooted on cycles.
2. In preorder, store each vertex's depth, cycle entry, total gain to that
   entry and first nonempty emission before it. Each depth has a sorted
   list of preorder positions. For a run shorter than the depth, the last
   position at the target depth no later than the start is its ancestor,
   since each subtree occupies a contiguous interval. Subtract its remaining
   gain from the starting gain. Follow emission links only while strictly
   above the stopping depth in distance from the cycle.
3. For a run reaching a cycle, consume the entire tail. Let i be the entry
   index, m the remaining actions and p the period. For
   `q, j = divmod(i + m, p)`, the final position is j. With P the prefix
   sums over the cycle, gain is `q * P[p] + P[j] - P[i]`. Byte offsets into
   a single cycle tape give the corresponding contiguous slice or suffix,
   whole tapes and prefix. Empty labels have equal adjacent offsets. An
   entirely silent cycle skips byte handling even for enormous m.
4. Share one immutable block of complete tapes per active cycle. Grow its
   repetition count to meet demand or double it, capped by a byte budget
   (default 2,048 per cycle). Supply references to this block and views of
   partial pieces to one final join. An oversized tape serves directly.
   A single complete bytes piece can be returned as is. Replacing a block
   leaves old results valid.

## Costs and admission

Let E be the total length of edge labels, R the number of cycles and B the
block budget. Setup calls the rule S times. The five S-sized graph visits
count indegree construction, source detection, peeling plus cycle walking,
cycle discovery scan and preorder. There are also linear array allocations,
S reverse traversal entries across roots and children, a label-length
accounting scan and packing at most E cycle bytes. Space is O(S + E + RB)
plus client-held answers. The growing blocks use at most RB extra retained
bytes and O(RB) cumulative construction bytes by geometric growth. Old and
new blocks can coexist during replacement.

A warm positive request costs O(1) control work when reaching a cycle,
O(1 + log w) otherwise for w nodes at the target depth. Add one visit per
emitting tail action, the block references and slice views, and up to O(L)
materialization for L answer bytes. Temporary references can be linear in L.
Dense, fresh flat results still require writing their bytes. Arithmetic
bounds assume word-sized values. Larger integers incur their actual addition,
multiplication and division costs.

The online gate counts requested actions only in runs of at least eight,
and builds when credit including the current request reaches 8S. It declines
graphs over 4,096 states by default. Zero-length queries return immediately.
The threshold is a heuristic. To break even, saved future linear iterations
including the triggering request must pay for decoding, graph visits, gate
checks, jumps, block maintenance and any extra output work. Prior iterations
are sunk costs. A cached one-step table already pays for decoding, so compare
the remaining loop cost against the extra indexing work. A few known starts
may favor indexing only their reachable orbits.

## Evidence

Run `python3 -B experiment.py` and `python3 -B check.py` here with Python
3.10+. The demo compares every complete result against a direct loop, the
same loop over a predecoded table and a direct loop memoized by (state,
length), adding the client's starting total on return. Memoization gets
one lookup per request, one insertion per miss and retains all miss answers.
Its printed counters cover misses only.

Each of the first three cases sends 18 lengths to 16 starting states.
The rules perform next-fit line breaking, overlapping substring counting
and bounded inventory reconciliation. Each case has 288 requests, 246,528
direct actions, 246,528 cached edge lookups and 180,928 actions on 256 memo
misses. Each shared run pays 17 gate checks, 48 direct steps, 256 indexed
requests and 16 zero-length returns. Counts below separate setup from
query work. These are deterministic work counts, with no timing inference.

| Rule | Setup calls | Graph visits | Tail searches / comparisons | Tail emissions | Direct / shared output pieces | Delivered bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Layout | 125 | 625 | 37 / 135 | 372 | 98,523 / 818 | 98,523 |
| Text scan | 24 | 120 | 4 / 13 | 0 | 0 / 0 | 0 |
| Inventory | 256 | 1,280 | 34 / 160 | 288 | 30,904 / 513 | 61,808 |

- **Dense output.** For 16 distinct lengths and 65,656 actions, both
  indexed variants joined 525,248 bytes. Sharing a 2,016-byte block cut
  repetition bytes from 524,496 to 2,016 but raised piece count from 43 to
  299. Byte counters describe logical operands, excluding allocator details.
- **Short runs after admission.** One long request followed by 512 short
  tree queries still requires all 1,288 emitting visits and adds 2,304
  ancestor comparisons. The gate cannot undo this switch.
- **Late admission.** For 256 identical eight-step paths with varying base
  totals, the final request triggers compilation. That costs 2,040 direct
  calls plus 256 setup calls versus 2,048 direct or eight memoized. Unused
  states contribute 16,320 label bytes. The one-step version stays cold.
- **Verification.** The check enumerates all 288 successor maps of sizes
  one through four, every mask of emitting states and 221,858 requests.
  Extra cases cover branching tails, silent cycles, block replacement,
  disabled blocks and a graph rejected by the size limit.

Known ingredients include deterministic finite-state transducers, functional
graph decomposition, Kahn's indegree peeling, preorder ancestor search,
prefix sums and geometric buffer growth. Binary lifting is another way to
compose long runs. The proposal combines a shared graph with ordered output
reuse across lengths and starting states. No novelty claim is made.
