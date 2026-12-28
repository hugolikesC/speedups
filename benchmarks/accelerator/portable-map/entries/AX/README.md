# Detecting repetition midway through a batch

Short inputs use a direct map. For longer inputs the first step is to check
the exact type of every item before any key comparison or hashing. A type
outside plain integers, strings and bytes, or a change of type anywhere,
sends the entire batch to direct evaluation. This also protects inputs with
expensive or invalid equality operations.

Each block of up to 1024 positions gets its own decision. In each half the
sample takes every sixteenth position before the last sixteen, then the
whole final strip. This covers every possible distance between two positions
in the half. For a distance below sixteen the strip alone suffices. For a
larger distance, moving the strip back by that distance covers a stride
position or the start of the half. Consequently a periodic pattern spanning
a half with a period shorter than that half must produce a sample repeat.
The two strips look for repetition near the middle and end even after a
stretch of unique items.

A sample repeat triggers an ordered dictionary of the block's actual keys.
A single sampled value still requires a full equality check before broadcasting
one answer. New keys are evaluated in first-occurrence order. Gathering by
key preserves duplicates, and membership checks work for any result including
False and None. On the direct path the result length catches StopIteration
that map would otherwise treat as the end of the input. Both paths report
that callback failure as RuntimeError.

The shared lookup lasts for one call. It is cleared before admitting a block
that could push it over 4096 distinct keys. Temporary key storage covers at
most one block at a time. Output assembly uses linear space. The expected
work is linear plus callback costs under ordinary constant-cost hashing and
comparison.

An isolated repeat can trigger unnecessary indexing. A short repeating
stretch between sampled positions or a period longer than a block can escape
detection. Either case preserves the answer. Type checks, slicing and probing
can dominate when callbacks are cheap, especially on unique inputs.
