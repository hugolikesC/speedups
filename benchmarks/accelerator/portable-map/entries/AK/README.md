# Reconstructing a mapped tuple by ordered lookup

For fewer than 64 items the entire job goes through the ordinary map.
Longer jobs can reuse results only after checking that every item has
the same exact type, one of int, str or bytes. The check compares type
objects by identity. A mismatch sends the whole input through the direct
path before any item comparisons or dictionary operations on the inputs.

For eligible jobs an exact count can prove that one call covers a constant
batch. Otherwise, blocks of up to 2048 positions use operator.itemgetter
with all their keys in input order. A full hit produces the tuple directly,
including repeats. A one-position tail has a separate scalar lookup.
A miss during this lookup cannot invoke the callback.

On a miss, a sample of the ends and interior can send a large block with
apparently new keys straight to map. Otherwise a temporary dictionary
lists distinct keys in first occurrence order. If more than three quarters
of the positions would require new entries, the block also goes through
map. Each block gets its own decision, so a long unique prefix cannot
rule out sharing later. A sample can miss repetitions between its probes.

For an indexed block, the loop calls the function on missing keys in order
and fills the table before reconstructing the tuple. Membership uses real
dictionary keys, so collisions and results such as None and False do not
stand in for misses. The direct path checks the result length and the
indexed path checks the expected table size. Both turn premature exhaustion
by StopIteration into RuntimeError. Other callback errors propagate.

Each call starts fresh. The reusable table holds at most 4096 keys. When
an insertion would overflow, only hits in the current block survive.
Temporary keys, samples and lookup tuples are bounded by block size.
Long jobs assemble the output in a list before making the final tuple.

Repeated keys can save expensive conversions. For cheap functions the
type pass and hashing may dominate. A late miss can discard almost an
entire lookup tuple, and rotating between large sets can evict useful
results. Large keys or results can still consume substantial memory.
