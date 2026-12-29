# Fold repeated halves before looking up results

Short inputs use nested map. On longer jobs, each stage evaluates a
constant sequence once. If two halves match exactly, it processes one
half and repeats the answers. Even distinct records can yield the same
sequence of layout choices.

For longer sequences, check adjacent pairs spaced about a square root of
the length apart. A sample with no repeats skips the full dictionary.
Otherwise count distinct keys and group them if at least a quarter of the
positions are duplicates. Dictionary order aligns keys with answers.
Python's itemgetter restores all positions in one call. Expansion proceeds
from the second stage back to the first.

Distinct inputs still pay for sampling and storing intermediate values.
Sampling can miss heavy reuse. At length 4096 it checks offsets zero and
one every 65 positions. If those keys are unique and every other position
holds one common key, that key gets evaluated 3969 times.
