# Can a large change reverse the live reader's lead?

The [live reader](../README.md) beat the other in-memory implementation
in all 64 measured comparisons on [four known histories](../RESULTS.md).
These histories shared much of the source between revisions. A large
replacement could make the cost of reading and checking the new objects
more important than the cost of launching Git. The persistent reader
also buffers up to 32 blobs while the original streams one at a time.

## Fixed test

Use six generated SHA-1 histories. Every history has eight commits, 32
ordinary Python files and eight directories under the root. Each file
contains an assignment, a function and an ASCII comment padded with x
characters. Give each edit a new function name and a different number
of trailing newlines so both jobs must change their answers. Preserve
the encoded result length within a history. Choose one size per history. Use 4 KiB,
128 KiB and 1 MiB per file. For each size, replace either one file or all
32 after the first commit, always with new content. A small change moves
to a different directory on every request. The first revision of each
pair has identical files. Keep all outputs, including the cold fill.

Use the two published workers, their [exchange code](../exchange.py) and
the same Mac, CPython 3.13.18 and Git 2.56.0. Memory starts a fresh Git
listing and a blob reader each time. Tree keeps a single process open,
remembers directory entries and recomputes IDs of received Git objects.
Both retain file results for the most recent request. No future IDs are
given to a worker. The parent waits for the full answer before sending
the next commit. The checks include line, byte and tab counts, then
outlines. Include the full output and all process costs. Exclude data
generation, independent verification and writing the timings.

The primary test is whether tree loses on counts when all 32 files
change and each is 1 MiB. The other cases show how dependence on size
and reuse changes the picture. For each pair of methods, exclude one
complete warmup and run eight measured rounds in four blocks. Reverse
the order within each block. Report memory / tree as a ratio of median
totals, how often tree wins and the initial and subsequent response
costs. Do not discard slow results. Publish all clocks, including the
warmup, and check complete answers and work against an independent
traversal of the generated repositories.

The tightly compressible comment is intentional. It lets us scale source
bytes without adding definitions or output. Git packing, hashing, reading
in groups, tree parsing and response handling can all affect elapsed time.
This experiment compares the two complete programs. It does not identify
a single cause for any difference or predict performance on ordinary
programs with the same file size.
