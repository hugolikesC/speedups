# Keeping repeated computations through one-use sweeps

The stream returns the complete vector of postprocessed integers, or the
positions of the best k entries in that vector. Every occurrence keeps
its own position. The two kinds of reuse have independent budgets.

## Admission without per-hit counters

Each bank consists of two dictionaries. The first lookup of a new key
puts its result in a probationary dictionary. The second moves it to
the main dictionary. Subsequent hits use ordinary dictionary lookup
without updating counters or list nodes. The source bank holds the
**final** integer, so a hit bypasses both callbacks. On a source miss,
the second bank can still reuse a post result from another source with
the same raw score.

Both banks can grow during a frame. On overflow each retains at most
C minus floor(C/8) entries, leaving space for later insertions. When
available, probationary entries get at least a quarter of that target
rounded down, with a minimum of one. Promoted entries get the remaining
places first. Each group retains its most recent insertions. This lets
a small group of established keys survive an arbitrarily long sweep of
single-use keys when the promoted group fits its share. Trimming the two
banks separately keeps both within capacity C. At zero capacity the
processor uses only local dictionaries for the current call.

One check warms four source keys that share two raw scores. At capacity
eight, all four keys and both post inputs stay promoted through six
separate sweeps of 23 fresh keys each. This depends on the intervening
keys being used once at both stages.

## Changes and equality

A watched miss records the names actually read as bits in an integer.
Each nonempty read mask owns one set of resident keys. All replacements
are applied first. Only genuinely changed fields enter the change mask.
A disjoint read set certifies reuse. The computation would see the same
first answer, then make the same next read, and so on through its whole
path. Repeated reads need only one bit.

Intersecting groups lose their results and their old read paths. For a
promoted key the probationary bank keeps a marker requiring a fresh
calculation before promotion. A refresh records the new path even when
the raw or final value stays equal. Postprocessing depends only on its
integer argument, so field changes never invalidate the post bank.

A short frame using only existing entries can retain its input order.
After those lookups all its keys are promoted. Any invalidation or source
eviction drops that shortcut. A matching input order can otherwise return
the immutable reply directly. Separately, exact equality of two ordered
**final** vectors certifies the same rank positions even after dependency
changes or a different input order. This second equality check can transfer
to a runtime that already tracks dependencies. Place it immediately before
an expensive deterministic consumer. It requires the complete input to
that consumer, including order and multiplicity.

## Costs and limits

With n items, expected dictionary work for mapping is linear in n plus
callback work on misses. For F fields, a read mask uses up to F bits.
A changed frame tests the occupied masks, then visits the owners of
intersecting masks. Trimming can revisit the resident keys and the new
entries. With G occupied masks, persistent storage is O(C + F) references
plus O(G F) mask bits and the integer values themselves. Temporary storage
can grow with the distinct inputs and read masks of a whole frame.
The mapped tuple also takes n references. The cost of integer hashing,
mask operations and comparisons depends on the number of bits involved.

Comparing final vectors can read every position. Ranking uses a first
maximum for one winner, a heap for small k and a stable descending sort
otherwise. The latter two cost O(n log k) and O(n log n) respectively.
Short, cheap jobs can pay more for bookkeeping than they save. Reuse can
also fail before the second touch, or when a sweep repeats enough keys
to displace old promotions. Many independent read sets increase mask
storage and update costs.

Run `check.py` without arguments for the hand examples, scan resistance,
cache bounds and randomized comparisons against direct ordered evaluation.
