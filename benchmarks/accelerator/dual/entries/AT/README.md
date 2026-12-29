# Finding repeated intermediate values in one pass

Suppose a venue numbers seats from zero, with eight seats in each row.
Preparation divides the seat number by eight and rounds down. Formatting
turns row zero into `Row 01`. Seats 0 and 7 can share that label even
though their input keys differ. A repeat of seat 0 can skip both steps.

## When to try reuse

Batches shorter than 32 use two nested maps. For longer batches the first
eight positions of each group check both stages for reuse. Those calls
produce real outputs. A hit enables that stage for the rest of the group
and gives a newly active stage one more group. To stay active it needs
hits on at least one eighth of the positions reaching it. When both
stages are inactive after sampling, nested maps handle the remainder.

The gaps between samples vary so a regular period can appear after a long
run of distinct values. In units of 15 positions, the eight windows start
at 0, 1, 3, 13, 32, 36, 43 and 52 modulo 57. Their directed differences
cover every residue modulo 57. Two offsets within the windows can differ
by any integer from -7 to 7. Together these cover every possible spacing
modulo the 855-position cycle.

For example, suppose the raw keys are distinct and the prepared keys are
eligible and periodic from the start, with period p from 1 through 4096.
Among the first p + 855 items, two sampled positions must be p apart.
Before the first hit, at most six cycles of 64 entries each could have
been stored, so the table cannot have been cleared. This guarantees an
opportunity for reuse. Short or irregular runs can still evade the sample.

## What is stored

Each stage uses separate dictionaries for exact integers, strings and
bytes. A key records its first stored output position. The current index
serves as the miss value, so even a result such as None or False is safe.
The current result is complete before processing the next item. Arbitrary
objects and subclasses bypass the lookup at that stage. Their equality,
hashing and truth tests are never needed.

Each stage reserves space for a whole group within 4096 keys. If space
runs short, an active table serves existing hits without adding keys.
An inactive table can be cleared. New useful keys can be missed during
this transition. Sampling, collisions, dictionary lookups and Python
loops can outweigh savings for cheap callbacks.

Callback errors propagate. The checked loop converts StopIteration to
RuntimeError. Each bulk map checks its output length immediately because
a callback raising StopIteration would otherwise silently truncate it.
