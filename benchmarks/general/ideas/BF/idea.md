# Jumping over unchanged actions after a splice

An insertion can shift thousands of output positions without changing any
of the actions that produced them. Keep runs attached to **unchanged
pieces** of the input. Jump over a piece only when its entering state
matches. Preserve the order and multiplicity of its emissions in a trace
whose coordinates move with the piece.

## Contract

`Replay(actions, step, size=32, guard=True)` takes a plain list and a fixed
pure function. Each `step(state, action)` returns a new state and a finite
ordered tuple of events. `run(initial)` returns the final state and a fresh
list of every `(current zero-based action index, event)`, in emission order.
Each run starts at the supplied state. Between runs, `splice(i, d, items)`
replaces the half-open range `[i, i+d)` by a plain list, with integer
`0 <= i <= i+d <= N`. Empty inputs and multiple edits are allowed.

States, events and actions are immutable values. Equal states must yield
interchangeable results on all continuations. Require total deterministic
steps, sequential access and no observable effects beyond the return
values. The caller supplies edit boundaries. If given unrelated snapshots,
charge for finding and verifying unchanged regions first. The only
automatic position adjustment is the action index. A step computing, for
example, even-line formatting must carry the relevant parity in its state.
Absolute positions in state can prevent reuse.

## What is cached

A rank-indexed AVL rope holds lists of B to 2B actions, where B is the
positive integer `size`. A single root leaf can be shorter. A splice exposes
the two boundary fragments, borrows one adjacent leaf if needed to reach
B, packs the middle by halving and joins the preserved sides. New nodes
start empty. Untouched subtrees keep their memos even when a rotation or
an insertion changes their absolute position. No content hash or search
for repeated strings is needed.

Each node has one memo `(entry, exit, trace)`. On an exact entry match,
return it. On a miss, interpret a leaf or evaluate the left child, then
enter the right child at the left exit. For a left run of length w the
parent's event sequence is the left trace followed by the right trace
shifted by w. This is sequential function composition with ordered
concatenation. It is associative because shifts add, so regrouping by
rotations preserves the result. A different entry can miss at an ancestor
and hit again at a descendant once the state agrees.

A nonempty trace stores a base and a body. A leaf body logs local records.
Two emitting children share their bodies via one fork containing the
distance between their bases. A single emitting child passes its body
through, shifting the base only for a right child. Empty traces disappear.
Thus p emitting leaves require exactly `2p - 1` body visits for p positive,
even under a deep silent prefix. Expanding left first with the accumulated
base gives each record its current index. These leaf and composition rules
prove exactness by induction, including repeated equal events.

In the test gate, `+` enables and `!` consumes the enable, emitting
`open, open, close`. From disabled, `+!!` and `!+!` finish disabled with the
same action counts but emit at indices 1 and 2 respectively. From either
entry, `!+` finishes enabled, yet only one entry emits. Sorting, removing
duplicates or validating only the exit would change the answer.

## Costs and admission

- Loading N actions copies N references into leaves and creates `2L - 1`
  nodes for L positive leaves. The first cached run still executes every
  action. One splice inserting A actions costs `O(log(L+1) + B + A)` for
  boundary work, packing and AVL joins. Join height differences telescope
  up each cut path. Also charge release of detached nodes, slots and
  records. Deleting a long interval can release linearly many objects.
- With H actions under disjoint hits, V probes and Z events, cached replay
  executes exactly `N - H` steps. Apart from those calls and reclamation,
  it costs `O(1 + N - H + V + Z)` for bounded state comparisons. A root
  hit costs `O(1 + Z)`. A single localized edit with unchanged state at
  the next surviving subtree needs only boundary interpretation, new path
  probes and output expansion. State drift can require a full scan.
- At rest the index owns N action slots, `O(L)` nodes, memo slots and
  trace links, and the cached leaf records. Count retained payload and
  state sizes separately if variable. A memo overwrite can release the
  old log. A hit never copies a whole log into an ancestor. Each returned
  list costs Z records independently of the cache.
- Compare the cost of **skipped step calls and direct scan iterations**,
  plus any avoided flat-list maintenance, against additional construction,
  edits, probes, equality checks, memo replacements, log writes, trace
  traversal, coordinate arithmetic, bypass walks and reclamation. Both
  paths must write all Z outputs. Weight the costs for the host program.
  A cheap callback or dense output can leave little room for a gain.
- The optional guard scans a single leaf directly. After two consecutive
  cached runs skipping under one quarter each, it can bypass memoization
  for the next four scans of uncached roots. A populated root still gets
  its lookup, and a good cached run clears the pause. Bypasses retain
  rope upkeep and plain traversal. Use the flat scan from the start for
  known one-shot work.

## Reproduction and counts

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+
from this directory. The experiment edits a flat list and the rope in
lockstep. Each row includes the initial query and 24 edited queries with
B = 32. Both final state and full output list are compared after every run.
These are operation counts on synthetic data. No time ratio follows.

| Input | Flat calls | Replay calls | Probes | Memo saves | Local records logged | Trace bodies visited | Final writes each |
|---|---:|---:|---:|---:|---:|---:|---:|
| Quoted field separators | 102,502 | 5,702 | 613 | 395 | 105 | 3,277 | 1,807 |
| Stock shortfalls with recounts | 102,502 | 6,532 | 615 | 410 | 178 | 1,531 | 2,454 |
| Drawing moves, turns and points | 102,502 | 9,352 | 707 | 503 | 334 | 3,487 | 3,652 |
| Two identical events per action | 102,502 | 5,702 | 613 | 395 | 11,404 | 3,487 | 205,004 |
| Increasing every suffix balance | 102,700 | 102,700 | 1,159 | 1,159 | 0 | 0 | 0 |
| Full replacements | 102,400 | 102,400 | 1,143 | 1,143 | 0 | 0 | 0 |

Both paths initially copy 4,096 references. The rope creates 64 leaves
and 63 branches, then saves 127 cold memos. For each of the first four
rows the flat edits insert 48 slots, erase 42 and shift 52,442 suffix
positions. The rope edits visit 356 boundary nodes, make 365 join calls,
write 2,385 temporary slots and 1,606 further leaf slots and create 393
nodes. Of the 520 nodes ever created, 151 remain. Slot counts measure
logical copies and displacements, excluding allocator internals.

The program prints cumulative totals including startup. Probes split into
hits and saves, with equality checks only at populated nodes. `links`
counts new binary trace forks and `rebases` counts right-only promotions.
Expansion also adds an offset at each visited fork and each cached output
write. Live and discarded counts give nodes, memos, local event records
and forks in that order. The final live traversal, differential comparisons
and data generation are harness work.

Frequent resets and local state agreement favor the first three examples.
The dense case still writes 205,004 records. Prepending a positive receipt
to an unbounded increasing balance changes every entry state. The guard
reduces drift probes from 3,223 to 1,159, adding 2,064 plain node visits
across 16 bypasses. It saves no callbacks. Whole replacement discards all
identity evidence, even when some values happen to agree.

The six-query `recover` case shows a guard failure. After one disruptive
prefix insertion, only the last item changes four times. The guard uses
24,581 of 24,581 direct calls. Disabling it uses 8,449 with 308 probes.
Prior misses alone cannot predict the locality of the next edit.

## Related techniques

The design combines familiar ideas from AVL trees, ropes, incremental
lexing, memoized state transitions and concatenation trees. Incremental
lexers can stop scanning when state and unchanged text agree. Here that
test applies to arbitrary surviving subtrees, with a separate sparse
trace to return all shifted outputs. The cache learns just the entry
encountered at each node, so it needs no enumeration of possible balances
or drawing poses. Alternating entries can evict one another.
