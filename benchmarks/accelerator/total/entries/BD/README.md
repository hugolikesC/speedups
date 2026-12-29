# Mapping repeated keys from a small dictionary

The runner counts occurrences of the first input and checks spaced
positions in larger batches. If neither indicates repetition, it prepares
each input once and repeats the test on the resulting keys. A uniform
batch needs one answer.

For short batches with apparent repeats, one setdefault lookup per key
returns its first position. Later positions copy that answer, including
None or False. Longer batches try a dictionary built from the first 64
keys when at most half are distinct. Otherwise they collect all distinct
keys first. The lookup pass restores input order. When indexing raw inputs
this route also shares answers across equal prepared values.

A repeated prefix followed by a single new last key forces an almost
complete lookup pass, another scan for missing keys and a second pass.
Only missing keys need new computations. Tables and temporary tuples can
take linear space.
