# Checking interval reuse with a label printer

Run `python3 -B audit.py interval.py candidate.py` with the two reviewed
source paths in that order. Both implementations receive identical calls
and are checked independently. A mismatch raises an exception with the
stream, operation number and arguments. Counts refer to API calls per
implementation.

## Oracle

A label occupies an integer number of rows. It starts on the next sheet
only if it would overflow the current one. The state is the occupied
height. Continuous roll printing uses a single state. Each reply includes
label count, total height, height weighted by absolute source position,
page breaks, the sum of relative page numbers, and the first and last
two placements. Every placement includes its absolute position, height,
ending row and a Boolean page break flag.

The ordered join shifts every page number on the right by the number
of breaks on the left. The independent oracle instead packs labels by
remaining space and counts the suffix affected by each break. Repetitions
keep the original position. For long runs the oracle fills the first
partial sheet and uses the triangular sum of page numbers for subsequent
full sheets, with a final partial group when needed. Both oracle methods
are compared on bounded runs.

Items and contributions reject comparisons and hashing. Checks cover
nested types, the supplied identity, mutator returns, original inputs
and retained replies after later writes and engine release.

## Coverage and limits

| Stream | Queries | Repetitions | Replacements | Clears |
|---|---:|---:|---:|---:|
| Catalog edits and previews | 56 | 18 | 19 | 3 |
| Split boundaries and cycle phases | 163 | 150 | 10 | 1 |
| Continuous roll | 33 | 8 | 8 | 1 |
| Cache turnover and shared cycle | 67 | 136 | 3 | 1 |
| Empty input | 2 | 0 | 1 | 1 |

The checked run matched all 681 calls per implementation and rechecked
1,266 saved replies across both. One probe starts a 64-item query at
position 63 after filling its cache group, then edits position 126 in
the next tile. Another starts a cycle at occupancy 35 and enters it at
occupancy 7 from a different starting state. Runs ending one step before,
at and after the original anchor test the composition order.

These examples exercise both sides of the 64-state storage threshold
and counts through 2⁶³ − 1. They cover selected layouts and edit patterns.
They cannot establish correctness for every callback. An edit in a gap
between two cached short ranges can evict both because the group tracks
only its outer bounds. Cache eviction costs are outside this audit.
