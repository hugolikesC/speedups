# Gathering cached values and ranking a large tie

Create a stream with `make(score, post, initial, k, capacity)`. Each
`apply(items, changes)` replaces the named fields and returns one immutable
tuple. With no k it returns final values in input order. With k it returns
the winning positions, including separate positions for duplicate keys.

## One lookup per occurrence

A dictionary subclass maps each source key directly to its final value.
Passing its bound lookup to `map` lets the interpreter gather the output
without calling a Python wrapper on each hit. Only a missing key calls
the scorer. A second dictionary shares the postprocessing result across
different keys with equal raw scores. Even at zero capacity both stages
share work within the current frame.

On a watched miss, collect the distinct fields read and index the key
under each field. A real change removes all those keys and their links
to other fields. The next evaluation builds a fresh path, including
dependencies on any newly taken branch. For a surviving key the first
read returns its original value. Inductively each later read and branch
is unchanged, so its final value remains valid. An unobserved field
cannot change this execution. All changes finish before gathering starts.

If the whole frame fits the capacity, remember its keys, final values and
reply. Equal keys with no invalidation can reuse the reply. Equal ordered
final values can also reuse a ranking after invalidation or reordering.
No earlier tuple is modified.

## Rank only the exceptions

For 128 scores with one high at position 18, one low at 90 and all
others tied, the first 119 positions in rank order are 18, then 0 to
17, 19 to 89 and 91 to 119. No comparison among those 118 tied
positions is needed to order them.

A three-position sample proposes a common value. A full tuple count
checks it. For frames of at least 32 positions with at most one exception
in sixteen, `compress` gathers the unequal positions in ascending order.
Stable descending sorting of the higher scores puts tied winners in
position order. Fill the remaining places from consecutive ranges of
the common score. Every exception before the planned exclusive end
extends that end by one, since the position cannot contribute a common
score. If the end exceeds the frame length, take that excess from the
stably sorted lower scores. A uniform frame needs just the first k
positions. Other paths use the first maximum, heap selection or stable
sorting. The sample and size thresholds affect only the work performed.

## Cost and limits

For n positions and r exceptions the sparse ranking takes
O(n + r log(r + 1) + k) work and O(r + k) extra space beyond the gathered
values. A missed sample can lead to a full sort. Counting and filtering
can add work on already ordered inputs. The implementation assumes
ordinary dictionary costs. Hashing and comparing large integers can
depend on their size.

Copying F fields takes O(F) work. A gather scores each distinct missing
source key once and calls the second stage once per distinct missing raw
value. Recording dependencies adds a set insertion per field read.
With capacity C, retained storage is O(F + C + CF) references
in the worst case. Each cached key has at most F links in each direction.
A frame can temporarily add n distinct keys and up to nF links.
Invalidation visits the removed paths. On overflow the source cache
rebuilds links for the current frame if it fits, otherwise for its last
ceil(C/2) positions. The post cache independently retains the newest
ceil(C/2) insertions on overflow. These policies can evict useful entries
on cycling inputs. Capacity zero skips dependency tracking and discards
both dictionaries' contents after every frame.

The ranking shortcut can be used independently after any exact score
transformation. In particular, rounding can create a large tie even when
the raw scores differ. Equal raw scores are unnecessary for this step.
