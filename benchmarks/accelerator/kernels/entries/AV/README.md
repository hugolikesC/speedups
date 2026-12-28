# Bounded repair of stable top-k results

Call `make(score, post, initial, k, capacity)` once, then pass each frame
to `apply(items, changes)`. A plain map uses `initial=None`. A field-aware
map takes a dictionary. With `k=None` the reply contains every transformed
value. Otherwise it contains the best k positions in descending value
order, with ties resolved by earlier position.

## Changes and reuse

The processor copies the fields and records which field names each cached
source actually read. An effective replacement invalidates all readers
of that field. Until a previously observed value changes, a deterministic
callback follows the same branches and obtains the same result. Replacing
the dependency set on every miss preserves this rule even if a new branch
happens to produce the old final value. A separate dictionary shares the
transformation across equal raw scores.

Only one ordered frame is retained, and only when its length fits the
capacity. On a repeat with at most a quarter of its length in invalidated
keys, allowing at least one, the processor uses a position index built
on demand. Full maps patch every affected copy and return a new tuple
when values change. A rank query can usually skip that expansion.

## The cutoff and its reserve

Order positions by the pair `(-value, position)`, smallest first. For a
retained frame of length n, select the first m positions using
`m = min(n, k + min(k, 16))`. This allows up to 16 spare places.
Save the last pair as an inclusive cutoff. Maintain exactly the sorted
pairs at or below this fixed pair.

For each edited position remove its previous qualifying pair and insert
its new qualifying pair by binary search. Unedited positions keep their
membership. If the list grows beyond m, truncate it and tighten the
cutoff. If it shrinks, leave the cutoff fixed. Every omitted position
still ranks behind every retained one. Fewer than k survivors require a
fresh selection. Otherwise the first k are exact. If every edited
position ranks behind the old kth pair both before and after its
change, the previous immutable reply still holds.

The repair budget B is `max(1, min(32, n // 8, n // m))`. On a repeated
order, index only the first B plus one occurrences of each source.
A copy needs consideration if the better of its old and new values
beats the cutoff, or ties it at an early enough position. These copies
form a prefix of the source's occurrence list. The extra occurrence
certifies overflow. For example, a check changes 87 copies to the cutoff
value but only one copy falls early enough to enter the reserve. The
processor needs one positional edit.

This capped occurrence index transfers to any stable ranking with a
deterministic value per source. A larger relevant change triggers fresh
selection from all current values. When the item order changes, discard
the position index. If both dense value vectors are available and of
equal length, try a bounded difference scan before selecting again.

## Costs and limits

Tuple equality and position discovery can each cost O(n). A fresh
selection uses a heap for a small prefix and stable sorting otherwise.
Repair moves O(B times (m + B)) list entries at worst, plus up to O(k)
for the reply. Dropping and later rebuilding a dense vector can each
cost O(n). Full sorting costs O(n log n).

With capacity C and F fields, retained data include at most C source
keys, C transformation inputs, C ordered positions and up to C times F
dependency links in both directions. Invalidation visits changed fields,
their readers and the invalidated keys' old links. A source overflow
keeps just the current distinct set if it fits. Larger sets use temporary
storage. A transformation overflow clears that cache. Capacity zero
retains only field values between frames. Within a frame, scratch space
can grow linearly with its length in addition to the caches and links.

Broad edits, frequent reordering and cheap callbacks can leave bookkeeping
unpaid. Integer arithmetic, hashing and equality depend on operand size.
Run `python3 -B check.py` for direct comparisons and cutoff invariants.
