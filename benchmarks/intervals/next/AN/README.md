# Sharing ordered cycle products across starting states

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
constructs an independent evaluator for valid interval calls. The two
optional arguments are keyword-only. The implementation uses its own
indices and accepts the original class for interface compatibility.

## Repeated positions

Visiting one fixed position induces a function on S states. Every step
also contributes an opaque value. The result of a walk depends on where
it enters a cycle. For instance, a cycle with edge contributions A, B, C
in order can start at B. Eight steps from B give B C, then A B C twice.
Using the product A B C from the beginning would change the order.

For a run of at least S steps, follow previously unseen states until one
repeats or reaches a known route. Choose the first repeated state as the
cycle's anchor. Save all proper prefixes starting there and the product
of a full lap. Walk the discovered states backward, prepending each edge
to the reduction leading to the anchor. Reset the distance and reduction
to zero and the identity at the anchor itself. A later path that reaches
an existing route inherits its anchor and products.

For any run reaching the anchor, subtract its approach distance and
divide the remainder by the cycle length. Join the approach, the required
number of **anchored** laps and the final prefix in that order. The prefix
also supplies the ending state. Only copies of an identical full lap are
regrouped. This requires associativity and a two-sided identity. Neither
the items nor the contributions need equality, hashing or an inverse.

The first traversal of U new states needs at most U singleton scans and
at most 2U joins for route construction. All singleton scans retain the
original item offset. Lap powers use repeated squaring. A four-bit window
of the lap count selects a product of these powers, cached on first use.
A 63-bit count uses at most 16 windows. Once the required window products
exist, combining them and attaching the two ends takes at most 17 joins.
A cached full lap count needs at most the two end joins. Initial powering
adds O(log(count + 1)) work. A short run ending before the anchor or
starting on an unknown path uses lazy binary jumps on reached states.
This can still cost one scan per step on a previously unseen path.

## Ranges, edits and memory

Short ranges use the scanner. The first uncached range of at least two
blocks also scans directly. Further long misses activate an aligned
binary tree with a clipped last block. Each complete node stores results
only for incoming states encountered there. Its left result supplies
the right input state. Partial leaves use their true absolute offsets.
A warm range uses O(log(B + 1)) node visits plus at most two partial
block scans when the needed entries are present, for B blocks.

Edits commit in order. Each changed position loses its repetition index.
Exact range replies are dropped and changed block paths invalidated for
all states. Touching at least half the blocks resets range admission.
The first nonempty batch copies the backing tuple. Clearing releases
all summaries while retaining the current items.

The array stores up to 256 exact replies. The active tree allocates twice
the next power of two P covering B blocks and resets above max(4096, 4P)
node-state entries after a call. At most 128 positions retain run indices,
each with 128 recent answers, at most 63 jump levels per state and one
route per reached state. Each cycle keeps at most 240 window products,
64 recent lap counts and one prefix per cycle state. These are counts of
entries. Large contributions, cache eviction and releasing old values
can be expensive. Many unrelated positions or incoming states can defeat
reuse. Validation of invalid calls and callback reentry is outside this
trusted-input interface.

## Reproduction

Run `python3 -B check.py path/to/interval.py`. The check uses opaque
values, ordered affine function composition, an independent stepping
oracle, full transition-table squaring, edits, clears and saved answers.

The following counts use one position whose transition advances around
a 127-state ring. Both implementations scan 127 singleton items per row.
The last row includes the first long run and reuses that same engine.

| Request sequence | Original joins | Candidate joins |
|---|---:|---:|
| Cold, 127 visits from one state | 126 | 251 |
| Cold, 2⁶³−1 visits from one state | 7294 | 315 |
| 2⁶³−1 visits from each of 127 states | 15748 | 574 |

One cold lap pays for suffixes it may never need. The long runs can
share complete lap products across different rotations. Counts exclude
dictionary operations, allocation and dispatch. Specialized arithmetic
and workloads with cheap direct scans may favor other methods.
