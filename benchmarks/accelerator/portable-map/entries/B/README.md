# A first batch with a distinct prefix

`run(function, items)` returns all results in input order. The callback
must be pure and deterministic, with immutable results. Every call starts
without a cache. The module has no imports.

Short tuples take the direct map path. For larger tuples the code checks
that every element has the same exact built-in type and that this type is
`int`, `str` or `bytes`. It compares type objects by identity. A subclass,
a mixture of types or any other input goes through ordinary map without
the algorithm comparing or hashing any elements.

## Looking for repetition

After the type check, the code samples each block of up to 4,096 items
at two different strides. Sampling uses keys alone. A repeated sample
triggers an exact count with an insertion-ordered dictionary. At least
one eighth of the positions must be duplicates to keep the table.

Direct work before the first such block is deferred. If no block needs
a table, one call to map covers the entire batch. Otherwise that prefix
runs first, followed by one evaluation per distinct key in the block.
Dictionary order preserves the order of first appearances. Lookups use
equality as well as hashing, so colliding keys remain distinct when
their values differ.

The next block gathers known results directly into the output until
the first miss. Its remaining positions get another opportunity to
use a table. This handles a change of vocabulary without keeping a
history of old keys. A previously evicted key can be evaluated again
at a later input position.

Results such as `None` and `False` have no special meaning. Every map
that invokes the callback has a known input length. A short result means
the callback raised `StopIteration`, which becomes `RuntimeError`.
Other callback errors propagate.

## Costs and limits

The output uses linear space. The sole reusable dictionary holds at
most 4,096 keys. Slices, samples and intermediate results are bounded
by the block size. With ordinary hashing, expected work outside the
callback is linear in the number of positions, plus key processing.

A long repetitive region can avoid calls even after a distinct prefix.
The sample can miss repeats or trigger an unhelpful count. Scattered
misses can repeatedly discard useful entries. On distinct data, the
type scan and sampling add work to a direct map. For cheap functions
that overhead can outweigh any saved evaluations.

Run `python3 -B -bb check.py` to check ordering, mixed and hostile
inputs, changing workloads, saved results and exceptions.
