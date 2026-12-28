# Conditional reads and an exact top-k prefix

Call `make(score, post, initial, k, capacity)` once, then `apply(items, changes)`
on the returned object. Callbacks must be pure and deterministic. With
`initial=None` the source callback takes just a key. Otherwise it also gets
a field reader over a private copy of the settings. Every frame applies all
absolute replacements first. The reply is a tuple of final scores for
`k=None`, or the top k position indices in descending score order with
earlier positions winning ties.

## Reusing work safely

One reusable set records the names read during a score call. Each cached
key has reverse links from exactly the fields in its last trace. A trace
with no reads needs no links. If none of those values changed, deterministic
execution sees identical replies up to each next read and follows the same
branches. A changed branch updates the links even when the final value
stays equal. Repeated reads create one link.

A useful optimization for other dependency trackers is to iterate a single
affected subscriber set directly. On a stable batch, each subscriber must
still reach that field. All reads before its first occurrence return the
same values. Maintaining links by set difference leaves this bucket intact.
When several observed fields change, a key might stop reading one of them.
The processor then snapshots their union before reevaluation. A change of
batch also requires a snapshot because eviction can remove subscribers.

## Position order

A retained watched frame with `4 * k < n` keeps up to eight extra ranked
positions. Each pair is a negative final score and a position. The last
pair bounds the omitted tail. An edited key whose best old or new score
at its earliest occurrence falls behind that bound cannot affect the prefix.

For relevant edits, remove the old occurrences and admit new ones up to
the old bound. Unchanged omitted occurrences still rank behind it. At most
one prefix width of occurrences per key can ever contribute, in position
order. Sorting these candidates yields an exact prefix as long as at least
k survive. One changed occurrence can be removed and inserted by binary
search. The reserve can shrink. Too few survivors, a large candidate pool
or dense edits trigger fresh selection. Reordering, insertion or deletion
rebuilds position order while preserving clean scores for overlapping keys.

## Costs and limits

- With ordinary hashing, stable invalidation visits the edits and affected
  subscriber buckets, plus scoring, post misses and trace maintenance for
  dirty keys. Comparing a distinct but equal input tuple can still scan all
  n entries. The first positional repair can build an O(n) occurrence index.
- For width w, a single insertion can shift O(w) references. Multiple edits
  can require O(w log w) sorting plus looking up affected runs. Reselection
  uses a heap for small prefixes or a stable sort, at worst O(n log n).
  A changed full tuple always costs O(n) to materialize.
- For capacity C, only the first C distinct current keys survive. Overflow
  uses frame-local memoization. A separate FIFO table retains up to C post
  inputs. Frames longer than C retain no order. Zero capacity preserves
  only field values across calls.
- With F fields and D active read links, live metadata uses O(F + C + D)
  entries. Hash tables can retain spare space after deletions, up to O(F C)
  link storage in the worst case. Scratch space adds O(n + C + F) entries.
  Integer sizes and callback work are additional. Frequent reshuffles,
  broad reads, cache churn and cheap callbacks can outweigh reuse.

Run `python3 -B check.py` with Python 3.10 or newer. The checks rescore
45,787 positions, sort independently and verify the entire retained prefix,
read links, capacity limits, earlier replies and caller inputs. They include
all 81 assignments of three possible scores to four repeated keys.
