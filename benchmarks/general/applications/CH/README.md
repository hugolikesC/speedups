# Priority inversions in a building maintenance route

A dispatcher groups work orders by building and floor to limit travel. As
service windows approach, some jobs become priority work. The report counts
each pair in which a routine job precedes a priority job. This is also the
number of adjacent swaps needed to put priority jobs first while preserving
the order within each class. Travel time and job duration do not weight the
count.

Each snapshot contains the complete route. Tab-separated rows give a ticket
code, building and floor, task, estimated minutes and a final priority flag.
Each line feed ends a record. A record is priority exactly when the byte
immediately before its line feed is an exclamation mark. Every other complete
record, including an empty one, is routine. An unfinished last line counts
only when its terminator arrives. These rules also define the result on
arbitrary binary fragments without text decoding.

The summary tuple contains routine count, priority count, pair count, first
byte and last byte. Each edge is a one-byte string or empty bytes for empty
input. For example, the rows in `b"A.\nB!\nC.\nD!\n"` give two routine
jobs, two priority jobs and three pairs. B follows one routine job and D
follows two.

## Combining fragments

The scan counts routine lines between priority markers. Each new priority
job contributes the number of routine jobs already seen. When joining two
summaries, add their pair counts and the number of left routine jobs times
the number of right priority jobs.

First correct a marker split between its exclamation mark and line feed.
The right fragment counted its first line as routine. Reclassify it and
subtract one pair for every other priority job on the right. This is the
only possible change to an internal classification. Keeping the outermost
bytes makes the result the exact summary of the concatenation, so grouping
the joins in any order that preserves byte order gives the same answer.

## Workloads and replay

Each seed produces 20 to 28 revisions across 9 to 12 buildings. Every
revision after the first moves one floor visit or a whole building visit
and updates flags as work approaches its service window. No edit locations
are supplied.

The independent implementation splits each complete snapshot on priority
markers and counts line feeds in the gaps. It uses linear work and up to
linear temporary space, with no prior snapshot retained. The streaming
scan uses constant auxiliary space. Joining two summaries takes constant
work for these input sizes.

Run `python3 -B check.py` with Python 3.10 or newer for both seeds, a
separate rank-based oracle, exhaustive short binary splits, arbitrary byte
values, unaligned chunks, empty input and retained replies.
