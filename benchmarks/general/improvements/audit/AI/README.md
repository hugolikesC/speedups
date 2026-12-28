# One edited word can displace every later line break

The paragraph repair algorithm can reuse the rest of a stream when a
revised line break coincides with a reference break at an unchanged word.
That condition is sufficient. Requiring the same alignment can make the
repair work depend heavily on which stream arrives first.

## A permutation test

Take 2,048 words of width 35. Two fit in a line of 72 columns with one
space between them. The first stream has 1,023 breaks at zero-based word
positions 2, 4, …, 2,046 and ends at column 71. Make 32 other streams
by replacing the first width with each integer from 37 through 68.
The first word now occupies a line alone. Breaks are at 1, 3, …, 2,047.
Each variant has 1,024 breaks and ends at column 35.

All pairs differ in just one byte. The first distinct stream becomes the
reference. The audit checks both orders against independent complete
answers and verifies the corresponding permutation.

| Reference | Unchanged-word break events visited by repairs |
| --- | ---: |
| Width 35 first | 32 × 1,024 = 32,768 |
| Width 37 first | 31 × 1 + 1,023 = 1,054 |

With the minority pattern first, the two sets of break positions are
disjoint. Every repair follows its displaced lines to the end. With the
majority pattern first, 31 repairs rejoin at position 1. Only the width
35 stream follows its breaks to the end. These counts follow from the
break positions and the stopping rule in the source. They exclude index
construction, comparisons, change detection, searches, the edited words
and output assembly. They do not measure elapsed time.

## Reuse from a fresh line at any offset

The audit includes a separate possible fallback. Store the complete
answer for a fresh line starting at each suffix of the reference. Once
the last changed word has been processed, finish the current line.
At a zero, count the break and use the table entry after that zero.
At a positive overflow, count the break and use the entry starting at the
overflowing word. If the incoming line is empty, use the suffix directly.
This handles an oversized word at a fresh line and consecutive zeroes.

The table can be built in one reverse pass. Charge each positive word
its width plus one and allow a budget of 73. Always admit at least the
first positive word. Prepending a word cannot move the greedy right
endpoint farther right. Trim words from the right until the first line
fits or only one word remains. A zero ends the window. The continuation
always begins strictly later, so its answer has already been computed.
The right endpoint moves left at most once per word.

For n words the table takes O(n) work and storage. At most 36 ordinary
words fit on a line, so after the final edit the fallback needs at most
one more break and a bounded number of width checks. It cannot skip
other edits. Discovering changes still reads input, and building this
table can lose when only one repair is needed or most repairs converge
quickly. One policy would build it only after displaced breaks in final
suffixes have accumulated a full paragraph's worth of work.

The same idea applies to a list of items packed into capacity-limited
containers in order. When a new container starts with no state carried
over, its suffix can be indexed by the first item, even if the original
packing never opened a container there. A running discount or a residual
capacity carried to the next container would need additional state.

## Checks

Run `python3 -B audit.py trial.py improved.py` with the two reviewed
sources. The oracle uses absolute arrival and completion times for the
queue, the words on each open line for wrapping and consecutive groups
split into runs of at most 255 for the raster. Both implementations are
checked for exact nested types, every answer in order and saved replies.

The tests include empty and unequal streams, duplicate streams, reference
switches, sparse mask limits, queue lane-width transitions, backlog changes
near group boundaries, raster splits and merges, and two exhaustive sets
of three edited word widths from nine choices. Separate checks compare
the proposed suffix table and its use at partial lines against the
paragraph oracle. The checks cover finite families of inputs.

Both methods agreed with the oracle on all 1,990 stream answers across
35 batches. The fallback passed 6,860 short continuations and 66 long
ones from the permutation example.
