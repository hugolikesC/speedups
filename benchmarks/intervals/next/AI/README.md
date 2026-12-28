# Repair scattered edits together and refine frequently changed blocks

Call `make(base, items, scan, join, identity, width=128, states=1)` to get
an independent evaluator. The implementation accepts the reference class
for compatibility and uses its own storage. It assumes valid, sequential,
nonreentrant calls. Items and contributions are immutable. Scanning a
nonempty tuple at its absolute offset must produce an outgoing state and
contribution. Scanning adjacent pieces in sequence and joining their
contributions from left to right must agree with scanning their union.

## Replacements and reads

The first nonempty replacement batch copies the input tuple into a list.
Apply assignments immediately in order, skipping identical objects. An edit
retires the repetition cache at that position and the whole-array reply.
For an existing tree, accumulate a bit mask per changed block. The mask
covers at most 64 pieces of size g = max(16, ceil(width / 64)). Several
writes before a read can share a single repair.

For a previously indexed whole array with one state, the first repair of
a block scans it once. A later partial change splits it in two and stores
both halves. Each subsequent repair can refine one more level along each
affected path. Clean siblings retain their summaries. Touching every piece
of a subtree replaces it with a single scan. Recompute affected parents
bottom up once per level. An identical contribution object in the one-state
case permits propagation to stop. Equality and hashing of contributions
are never required.

With B blocks and d distinct changed blocks, the upper tree visits at most
O(d (1 + log(B/d))) parents for d positive. Each level has at most d affected
parents and the number of possible parents halves at each level. Within
a block of width W with r pieces, consider T successive repairs each
touching one piece. The first repair reads at most W items. All splits
together read at most W ceil(log2 r) items because each level partitions
the block. The remaining scans read at most Tg items. These bounds assume
the refinement survives between repairs. Extra joins, multiple dirty pieces
and repeated loss of the index can erase the advantage.

Other indexed reads retire changed paths before using the tree. A cached
parent requires its real children, so removal can stop at a missing node.
Store results by incoming state and feed each outgoing state to the next
piece. Scan partial edges directly. Empty queries preserve state and return
the identity. Up to 512 exact range replies use a journal of at most 32
changed positions. A reply is reusable if no later write lies inside it.
Journal overflow drops these replies. Short reads can bypass the tree.

## Repeating one position

Keep the original offset and follow single-item transitions from the
requested state until the count is reached or a state recurs. On a cycle,
keep separate ordered summaries for the initial path and cycle prefixes.
Compose whole cycles by doubling, then append the remaining prefix. This
uses O(min(count, states) + log(count + 1)) callback work for a cold walk.
Different starting states may duplicate path storage.

For P the next power of two covering B blocks and S states, the tree uses
2P slots. Separate budgets of max(4096, 4P, 4S) count stateful tree fills
and walk extensions. Exceeding one clears that cache after the call. Each
walk has at most 63 powers and eight recent long replies. These limits
count entries. Contribution sizes, callback costs and releasing retained
objects also matter. `clear()` drops all derived state and preserves edits.

## Checks

Run `python3 -B check.py path/to/interval.py` with the trusted reference
module. The checks include opaque unhashable inputs, ordered traces, clipped
blocks, duplicate assignments, independent engines, empty intervals,
large repetitions and saved answers. The implementation omits validation
of malformed inputs, reentry checks and diagnostic methods.

The sum check begins with 2,053 zeros and width 128. After the initial
whole-array read, each of 64 rounds writes one position in each of four
512-item quarters, then reads the whole array. The paired variant adds
a second write 64 positions away in each selected block.

| Input | Evaluator | Scan calls | Items scanned | Joins |
|---|---|---:|---:|---:|
| First read only | Reference | 1 | 2,053 | 0 |
| First read only | Candidate | 17 | 2,053 | 16 |
| 65 reads, 256 edits | Reference | 270 | 36,362 | 772 |
| 65 reads, 256 edits | Candidate | 382 | 12,245 | 1,440 |
| 65 reads, 512 edits | Reference | 270 | 36,362 | 772 |
| 65 reads, 512 edits | Candidate | 609 | 15,877 | 1,888 |

The cold read pays extra setup. The scattered runs trade fewer scanned
items for more calls and joins. In a separate ten-state walk of 2^63 − 1
visits with three initial steps and a seven-step cycle, both evaluators
scanned ten items. The reference made 546 joins and the candidate made 97.
These counts exclude bookkeeping and output storage.
