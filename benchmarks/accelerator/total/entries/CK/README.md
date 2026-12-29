# Finding distant repeats before building the output

Each stage checks short sequences in full. For longer ones, let s be the
integer square root of the length. Sample both ends to depth s and a
grid spaced s positions apart. For any lag p, the first sampled index j
at or beyond p has j minus p in the sampled prefix. Every exact period
therefore produces a match.

A match triggers grouping in dictionary insertion order, with one call
per distinct key. This favors expensive callbacks on repeated blocks.
Answers flow directly into the raw key table when present, leaving just
one expansion to the original order. Constant keys allow tuple repetition.

Sampling can miss concentrated reuse. In 10,000 entries, give the first
and last 100 positions and each zero-based index divisible by 100 a
distinct positive integer. Fill the rest with zero. The sample sees no
duplicates.
