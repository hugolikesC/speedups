# Counting overlapping byte words

Each request searches its own slice. One byte needs an equality count.
Words of two to eight bytes use fixed-width comparisons at every start.
A handful of candidates can be checked directly without building a table.

For longer words, classify the final two bytes of each window by an
eight-bit tag. A matching suffix tag requires full verification. Any shift
shorter than the word length minus one must align both bytes with an
earlier pair. Taking the nearest earlier pair with that tag cannot skip
a match. Collisions can add checks.

Each byte advanced restores one unit of a capped budget for probes and
comparisons. On exhaustion, Shift-And tracks all matching prefixes in a
64-bit mask per scan. Two scans overlap by one byte less than the word
length to count disjoint starts. An odd final start gets a separate check.

Work is linear per request. Repeated ranges incur fresh scans and setup.
