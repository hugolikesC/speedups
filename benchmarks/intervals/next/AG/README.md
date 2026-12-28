# Cache the two sides of an editable window

Use `make(base, items, scan, join, identity, width=128, states=1)` with
valid inputs. This engine ignores the base argument. It assumes one caller,
immutable data and results, and pure callbacks. Scanning adjacent pieces
in order, passing the state forward and joining their contributions, must
equal scanning the whole. The join needs a two-sided identity and must
be associative.

## Whole-array queries

A change to a small part of a document can leave two long regions intact.
On a whole-array query, take the block span of the edits since the last
whole answer. If it covers at most half the blocks and includes at least
as many changed blocks as clean ones, try it as a window. Cache the
prefix and suffix separately for up to four incoming states each.
The suffix uses the state leaving the window. If this state changes, only
an entry matching the new state can be reused.

Subsequent edits inside the window leave both side functions valid.
Rescan the window and join in order. In a one-state scan, a second edit batch
confined to the same single position lets us split the window around that item.
Combine its two interior neighbors with the cached outer pieces once.
Further changes there need one singleton scan and two joins. A change
elsewhere inside the window drops this refinement. No contribution
comparison or inverse is required.

For example, repeated changes in one record can affect a list of leaders,
a minimum with positional ties or a concatenated document.
The same split works for stateful scans such as finding transitions,
although a new suffix state may require a fresh scan of the entire tail.

## Admission and fallback

* Up to 256 exact range and repetition replies share a bounded cache.
  The first nonempty edit batch copies the initial tuple to a list.
  Writes occur in order and only identical objects can skip a write.
  A change clears exact replies and retires powers for that position.
* Misses shorter than two blocks and arrays with fewer than three blocks
  use direct scans. Other range misses accumulate requested length.
  Without a usable window, admit a tree after two array lengths of prior
  demand, or one length for an edited whole-array query. Until admission
  there is no tree allocation. An admitted tree takes priority.
* Edits touching more than a third of the blocks and spanning more than
  half discard the range index, window and demand count. The next long
  miss scans directly. This deliberately risks giving up reusable work.
* The flat binary tree holds one incoming state and reply per visited
  node. Edits invalidate paths before indexed reads. Each cached parent
  requires its children to exist, so invalidation can stop at an empty
  slot. Bounds clip the last leaf. Interior blocks use aligned subtrees
  in order and partial edges use direct scans.
* Each repeated item has a list of powers of two per reached state.
  Doubling passes the first half's outgoing state to the second half.
  Both halves use the same absolute index. Count zero and empty ranges
  return the incoming state and identity. Clearing keeps the data only.

## Costs and checks

For B blocks the tree allocates O(B) slots. After a whole query fills
the tree, repairing one changed leaf for another whole query in a
one-state scan takes at most one block scan and O(log B) joins.
A new state can force an entire rescan. Cold repetition of length c with
S states takes O(S log(c + 1)) node work. Power lists have at most 63
entries each. They are discarded before a repetition miss if there are
more than max(1024, 2S) lists. One miss can add at most S. Storage costs
also depend on contribution sizes. A large immutable output or a costly
join can dominate any reduction in scanned positions.

Run `python3 -B check.py PATH_TO_INTERVAL_PY` on Python 3.10 or later.
Checks use independent ordered traces, opaque items and contributions,
silent steps, repeated positions, mixed operations and a five-state
cycle up to the largest permitted count.

Each row below covers 16 full queries on 4,099 integers with width 64,
each preceded by a batch of edits. The counts include first use. A visit
is one item presented to the scanner.

| Edit pattern per query | Base visits | Window policy visits | Base joins | Window policy joins |
|---|---:|---:|---:|---:|
| Same single position | 9,094 | 4,177 | 162 | 34 |
| One edit in each of 24 adjacent blocks | 29,702 | 27,139 | 428 | 16 |
| One edit in every other block across 47 blocks | 29,702 | 65,584 | 750 | 0 |

The single-position run reads 4,099 items, then 64 during refinement,
then one per remaining query. The last run shows a cost of refusing the
tree. It reads every item every time. The counts exclude copying, cache
lookups, invalidation and allocation. They do not predict elapsed time.
