# Deferring repairs to an editable interval index

Use `make(base, items, scan, join, identity, width=128, states=1)` on
trusted inputs. The implementation is independent of the supplied base
class. It supports half-open queries, repeated visits to one position,
ordered replacement batches and clearing the cache. Calls are sequential.
The scanner must respect absolute offsets and incoming states. Joining
adjacent contributions in order must agree with a single scan, and the
given identity must work on both sides. Items and contributions must be
immutable. The implementation omits input validation and reentry checks.

## When to index

A small dictionary keeps up to 64 exact range answers, including the
incoming state. For an edit batch of up to 128 writes, a sorted list of
positions permits one lower-bound search per cached interval. A single
cached range needs only an intersection check. Larger batches clear this
dictionary on change. Writes commit in order, so the last write wins.
The first nonempty batch copies the original tuple to a list.

The index starts absent. A qualifying miss spans at least four block
widths and one eighth of the input. Two such misses from the same state
must overlap by at least half the shorter length. The total width of
blocks touched since the previous qualifying miss must also be less than
one third of the overlap. These tests use positions alone. Admission
allocates a flat binary tree with fewer than four slots per block. Scans
populate only requested nodes. Short ranges below two widths stay direct.

## What an edit costs

Record the distinct dirty blocks across batches. Before the next indexed
read, clear affected paths up to the first missing node. Every populated
ancestor required both real children, so stopping there is safe. Each
node holds answers for the incoming states actually reached. Partial edge
scans and aligned interior nodes pass the outgoing state to the next
piece. A clipped last block never introduces extra input.

A complete tree with one possible state allows a stronger repair on
whole-array queries. Rescan each dirty block once. Only schedule its
parent when the new contribution is a different object. Recompute
scheduled parents once per level, left child before right, and apply
the same rule again. Because the state is fixed, the identical immutable
object proves that propagation can stop. Fresh equal objects merely cause
extra work. No equality or hashing of contributions is needed.

Before admission, edits to a third of the blocks cancel the evidence for
building a tree. An active tree normally retires at half the blocks.
After a whole-tree repair schedules at most one parent per two dirty
leaves, the threshold rises to three quarters until another repair
changes it. This estimates the usefulness of keeping clean summaries.
The thresholds affect work only.

With B blocks and D distinct dirty leaves, at most
O(D times (1 + log(B/D))) nodes lie on their combined paths for D > 0.
Identity can stop the repair earlier. A stateful miss can require new
states throughout a clean suffix. A cold query can scan every requested
item. Retiring a tree pays for releasing its entries. Multi-state trees
retire after a query exceeds max(8192, 4B) stored pairs.

Repetitions have a separate cache of up to 64 positions. Each position
holds at most 64 exact replies and a list of powers of two per reached
state. A power joins two smaller powers at the same offset, taking the
right input state from the left result. A cold count C takes at most
O(S log(C + 1)) pair computations for S states. Across positions there
are at most 64 times 63 times S power pairs. Editing a position releases
its entire record. Full dictionaries clear on the next new key. These
bounds exclude the size of each result and the cost of application code.

## Checks and limits

Run `python3 -B check.py /path/to/interval.py` against the reference.
The checks include unhashable opaque values, ordered concatenation,
multiple states, duplicate writes, large repeats and retained replies.
The table records scanner input positions and joins on 1,024 items in
64 blocks. The minimum reducer returns the winning object.

| Request after edits | Reference positions | Candidate positions | Reference joins | Candidate joins |
|---|---:|---:|---:|---:|
| Warm full query, eight touched blocks | 128 | 128 | 31 | 0 |
| Next full query, 24 touched blocks | 384 | 384 | 48 | 0 |
| Repeat 32 disjoint short queries after 16 outside edits | 384 | 0 | 0 | 0 |
| Second full query after 24 touched blocks | 1024 | 1024 | 63 | 0 |
| One further edit and full query | 16 | 1024 | 6 | 63 |

The last two rows show a bad admission decision. Refusal postpones
building the index just before a sparse edit would benefit from it.
The counts omit lookup, slicing, setup and release costs. Cheap scans,
frequent cache turnover and joins that always allocate fresh objects
can leave too little work to offset those costs.
