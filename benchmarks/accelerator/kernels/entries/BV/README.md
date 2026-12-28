# Incremental replies for repeated keys and tied scores

Create a stream with `kernel.make(score, post, initial, k, capacity)` and
call `apply(items, changes)` once per frame. A plain stream has no fields.
A watched stream owns a copy of the fields. Both support a full map or
the first k positions in decreasing final score and increasing index order.

## Two indexes with different jobs

Each watched source key records the distinct fields its last evaluation
read. The inverse index maps fields to their readers. A second index for
a retained layout maps each source key to **all** its positions in order.
This separation lets one re-evaluation repair many occurrences.

The stream applies replacements and unions readers of fields that actually
changed. A key outside that union follows the same deterministic reads,
including all branch decisions. A stale key loses its old registrations.
If requested it gets a fresh trace, even when the final value stays the
same. This matters when a selector changes which field supplies a value.
The pure second stage has its own cache keyed by its integer input.

A new order or length rebuilds the layout. For an unchanged layout only
stale, present keys need evaluation. Full maps patch a private vector at
the positions of keys whose final values changed. A new tuple snapshots
the vector when needed. Previously returned tuples remain valid.

## Ranking with ties

A retained watched ranking groups positions by final score. Within each
group, position IDs stay sorted. Departures precede arrivals so simultaneous
swaps cannot remove newly inserted positions. Up to eight insertions or
removals per group use bisection. Larger moves rebuild the touched group
using set difference or a sorted merge of position lists. Concatenating
groups in decreasing score order and stopping after k positions gives the
exact ranking, including every occurrence of a repeated key.

Let the previous last winner have score s and position p. If the larger
of a moving key's old and new scores is below s, none of its occurrences
can affect that prefix. The same holds at equality if the first occurrence
is after p. If every move passes this test the old reply survives. Bucket
membership is still updated for later frames.

A second shortcut handles an extreme winner changing its margin. When
one key owns a whole group and moves to an unused score, rename the group.
With at most sixteen groups, check for a score strictly between the two
values. If none exists, every ordering relation survives. In the 384-site
test, a key at 100 positions first rises above the tie and then doubles
its lead. The second move needs one source evaluation, a bucket rename
and a check of two scores. It leaves all 313 winners in their old order.

## Cost and limits

On a reused layout, work includes field updates, traversed reader sets,
old and new dependencies, and the callbacks on misses. Tuple equality
can inspect all n items when the caller supplies a distinct equal tuple.
After that comparison a local repair needs no Python loop over unrelated
sites. A changed full reply still copies n references. Ranking can cost
O(D log D + k) to order D distinct scores and emit the winners. Bisection
can shift a whole list. Rebuilding a touched group of size b can cost
O(b log b). These costs can dominate with many different scores, rapidly
changing layouts or widespread invalidations.

With F fields and capacity C, retained space is O(F + C + FC) references
in the worst case, including field dependencies. This counts integer
objects at unit cost and assumes ordinary dictionary behavior. Each
cache retains at most C keys. Overflow keeps the first C distinct source
keys in the current frame and the latest C inserted post inputs. Layouts
longer than C are discarded. Temporary storage can include all n items.
Zero capacity releases both caches after each frame.

The transferable part is comparing final values **after** renewing read
dependencies, then propagating only real output changes through the
position index. The ranking representation can be chosen independently.

Run `python3 -B check.py` for hand checks, randomized differential tests
and tied-score cases. The checks also verify cache bounds, reverse indexes,
caller inputs and saved replies.
