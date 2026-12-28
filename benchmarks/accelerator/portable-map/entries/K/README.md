# Mapping a batch with bounded reuse

`run(function, items)` takes a tuple and returns a plain tuple in input order.
The callback must be pure, produce immutable results and give equivalent
answers for equal plain values of the same type.

Batches shorter than 32 go straight to `map`. For larger batches, the first
type can rule out reuse immediately. Otherwise standard iterators check the
identity of every input type before any value comparison or hashing. Only a
uniform type of exactly `int`, `str` or `bytes` qualifies. All other batches
call the function once per position. The iterator helpers are
imported only after the length and first-type checks.

For an eligible batch of equal values, one answer fills the tuple. For other
eligible batches of up to 4096 positions, a dictionary identifies first
occurrences in insertion order. If every key is distinct, the ordinary map
already gives the final order. For repeated keys, `itemgetter` gathers the
answers from the dictionary in the original order.

Larger jobs use blocks of 2048 positions. A complete hit takes one gather.
On a miss, `filterfalse` keeps uncached positions in order. Their count bounds
the number of new keys. If the bound exceeds available space, only current
hits survive. These hits and the new keys fit within one block. A dictionary
then removes duplicate misses before evaluation. An evicted key can be
computed again on a later occurrence. The final single position is handled
separately because a one-key getter returns a bare value.

No lookup spans jobs. The dictionaries together cover at most 4096 distinct
keys. Temporary blocks have bounded size. Large jobs accumulate a list of
output references before constructing the final tuple. The map helper checks
the result length so a callback raising `StopIteration` becomes a
`RuntimeError`. Other callback errors propagate.

Repeated regions can save calls even after a long unique prefix. The type
pass, hashing and temporary storage can cost more than direct mapping for
cheap callbacks or mostly distinct values. Capacity checks can discard useful
entries early when many misses repeat the same key. Heavy hash collisions can
make dictionary operations expensive.

Run `python3 -B -bb check.py` with Python 3.10 or later.
