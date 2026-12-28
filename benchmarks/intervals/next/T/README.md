# Exact reuse for ordered interval products

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
creates an independent evaluator with `query`, `repeat`, `replace` and
`clear`. The base argument is unused. Supply valid inputs, immutable items
and summaries, a pure deterministic scanner with absolute offsets and
plain integer states, and an associative ordered join with a two-sided
identity. Any split must agree with the unsplit scan, passing the first
output state into the second piece. The implementation trusts this
contract and omits input validation.

## Which products survive

For one state, summarize aligned blocks. When partial requests justify
indexing, try to represent every suffix ending at each block by one of
the block summaries. Maintain a stack of positions. For a suffix starting
at block i, the first stack position at or after i represents its result.

Append a block with contribution X and join the top representative Y
with X in that order.

* If the join returns Y itself, stop. All earlier starts that extend this
  suffix are unchanged by associativity.
* If it returns X itself, pop Y. Every start that previously chose Y can
  now use X. Continue with the next representative.
* If neither certificate holds, discard the stack index and build an
  ordinary ordered segment tree from the existing leaves.

Push the new position and save the stack as a bit mask. The rule follows
by induction from a single leaf. It uses only actual object identities,
so it also works when some unseen pair would return a third value.
Each position is pushed once and popped at most once during construction.
A lookup uses the mask at the last full block and its lowest set bit
at or after the first block. Unaligned edges use the original scanner.

After edits, resume at the first changed leaf. Beyond the last change,
the old stack is reusable once the positions match and no changed leaf
survives in it. Then both the representatives and all remaining inputs
agree. A repair can still reach the end. In tree mode, propagation
stops at a node whose recomputed contribution is the previous object.
Equal values in fresh objects do not establish this certificate.

## Repeated transitions

At a fixed index, one scan defines an edge from the incoming state to
the outgoing state with an opaque contribution. Follow edges until the
requested count, a known route or a repeated state. A repeated state
proves a cycle. Choose that state as the cycle origin. Record the ordered
product for reaching it from each visited state by prepending edges in
reverse discovery order. All entrances share the same cycle prefixes
and powers. A query combines the approach, complete laps and a final
prefix. A short walk ending before the origin uses its original edges.

For a lap contribution C, if squaring a power C^p returns that same
object, then C^(2p) = C^p. For any q at least p we can replace q with
p + (q mod p). This preserves the remainder even when C itself is not
idempotent. A cold walk takes at most S singleton scans and O(S + log q)
joins for S possible states and q positive repetitions. The state count
can be large enough for every requested transition to be distinct.

## Costs and limits

A whole-array miss of at least two configured blocks can build the tree
immediately. Partial indexing waits until long misses total at least
twice the array length. Partial blocks target a quarter of the configured
width, enlarged to cap the count at 4,096. For B blocks, the stack uses
O(B) joins and O(B²) bits in the worst case. Python bit operations depend
on mask length. The tree uses O(B) entries and O(log B) joins for a
general aligned range or one leaf repair. Both paths pay to scan all
items when building the index. Sparse hot regions in a large array and
frequent edits to early stack representatives can make this unattractive.

With multiple states, long queries can reuse aligned fragments only at
matching offsets and incoming states. A shared cache holds up to 512
range, fragment and repetition answers. An actual replacement clears it,
invalidates the edited positions' transition graphs and defers dirty
block scans until indexed use. The first edit batch copies the input to
a list. Graphs are discarded together above max(8192, 2S) stored vertices.
Each cycle stores at most 63 powers. These limits count references.
Large contributions, especially materialized sequences, can dominate
memory and callback cost. All caches belong to one evaluator.

## Checks

Run `python3 -B check.py PATH_TO_INTERVAL_PY` on Python 3.10 or later.
The checks cover opaque unhashable values, order, state, absolute offsets,
duplicate edits, clipped blocks, identity results, interleaving, clearing,
saved replies, a transition to nonselective joins and huge repetitions.

Measured in callback inputs and joins, the deterministic checks give
the following counts. Each cell lists positions scanned followed by
join calls. The last row continues from the preceding full query.

| Work | Original | Candidate |
|---|---:|---:|
| 97-state cycle, 2^50 visits from state zero | 97 / 4,298 | 97 / 258 |
| 192 partial queries on 2,048 increasing items | 9,979 / 1,348 | 7,451 / 588 |
| One cold whole-array query on those items | 2,048 / 0 | 2,048 / 63 |
| 64 point edits and whole-array queries | 4,064 / 441 | 2,048 / 1 |

The cold full query shows the cost of eager tree construction. The edits
all change position 2,016 while the reduction returns the original object
with the lowest score. After the first edit the same neighboring object
wins the leaf. The counts omit Python indexing, cache maintenance,
allocations and differences in callback costs.
