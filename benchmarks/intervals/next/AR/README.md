# Caching stable gaps between recurring edits

An editor may keep changing just a few parts of a large array while
requesting a summary of the entire array after every change. A block
tree still has to scan each modified block and join the path back to the
root. This engine learns the locations of repeated edits and stores the
summaries of the unchanged gaps between them.

## Interface and assumptions

Use `make(base, items, scan, join, identity, width=128, states=1)`.
The implementation is independent of the supplied base class. It supports
`query`, `repeat`, `replace` and `clear` on valid inputs. The caller supplies
immutable items, pure operations and a two-sided identity. Splitting
a scan must preserve its exact result when the right side receives the
left side's outgoing state and the correct absolute offset. Contributions
combine in order with an associative join. Calls are sequential. Input
validation and reentry checks are outside this trusted-input interface.

## How the edit history pays for reuse

Replacements commit in order. The first batch copies the backing tuple.
Until the next nonempty query, keep the lowest and highest changed
positions per block. Repeated writes invalidate a block once. If two
successive sets of pending edits reach whole-array queries and cover
the same set of at most eight blocks, predict a span inside each block.
Keep a repeated pair of endpoints exactly. If the endpoints moved,
allow the whole block to change. Merge adjacent spans and decline a
plan covering half the array or more.

The plan alternates fresh scans of these spans with summaries of the
gaps. Each gap stores a reply per incoming state as needed. Any edit
outside the selected spans retires the plan before use. A change to
the outgoing state of an edited span can require a new scan of the
next gap. No unchanged gap is used with an unverified input state.
The pieces partition the array, so left-to-right composition gives
the same result as a single scan.

For H spans covering D items, a whole query with warm gaps scans D
items and needs at most 2H joins. Repeatedly changing one interior
position therefore needs one item scan and two joins after warm-up.
Building the plan can cost a full traversal. It pays only with enough
subsequent use to cover discovery, gap construction and release.

## Other operations

A lazy binary block tree supplies wider ranges and initial gap results.
A single dirty block under a valid single-state root can be repaired
bottom up, stopping when a contribution is the same object as before.
Other changes invalidate affected paths, or discard the tree when at
least half the blocks and at least two blocks change. Clearing drops
all summaries and history while retaining current items.

Repetition caches successive powers of a single item at its original
offset. Each doubling feeds the first half's state into the second.
For S states and positive count C this costs at most S one-step scans
and O(S log(C + 1)) power entries for a cold item. Replacing the item
removes its powers immediately.

For B blocks, the tree uses O(B) slots and bounds state entries per
node by the larger of one and 8192 divided by the rounded-up power of
two block capacity. Other caches hold up to 64 exact partial replies,
one whole reply, nine gaps with up to S replies each and powers for
32 positions with up to 63 levels per reached state. Entry counts
exclude the sizes of the opaque contributions.

## Checks and counterexamples

Run `python3 -B check.py /path/to/interval.py` on Python 3.10 or later.
The checks use independent chronological references, opaque values,
offset-dependent state changes, repeated writes, empty queries, retained
answers and repetition counts up to 2^63 - 1.

The diagnostic starts with one whole query over 4,096 zeros, block width
64. Each edit writes the next integer at position 211 and is followed by
another whole query. A scan adds the current item to the state modulo
the state count. The counts include setup and the initial query.

| States | Edits | Original items scanned | Candidate items scanned | Original joins | Candidate joins |
|---:|---:|---:|---:|---:|---:|
| 1 | 80 | 13248 | 4302 | 537 | 233 |
| 5 | 80 | 28608 | 19838 | 761 | 473 |
| 1 | 0 | 4096 | 4096 | 0 | 63 |
| 81 | 80 | 316608 | 314934 | 4961 | 5025 |

The first wide query can build a tree that is never reused. With 81
states every edit reaches the suffix in a different state. Unchanged items
alone then offer little reuse. Scattered edits can repeatedly discard a
plan, and expensive joins can dominate scan savings. These counts omit
dictionary operations, slicing, allocation and callback-specific costs.
