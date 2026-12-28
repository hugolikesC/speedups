# Audit of page layout across interval edits and repeated items

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with
two trusted source files. The check imports both and tests their public
operations against an independent layout calculation.

Each item prints a block of lines that must fit on one sheet. The state
counts occupied lines. A block that would cross a page boundary leaves
the remaining lines blank and starts on the next page. Filling a page
exactly advances to line zero. The ordered summary carries the number
of blocks, page advances, wasted lines, sum of starting page numbers,
ink units and the first and last three placement marks. Marks contain
the original item offset, line and ink units. Joining two summaries
shifts every starting page in the second by the first one's page count.
Swapping the summaries can change both this sum and the marks.

For ordinary edits the oracle uses an absolute line cursor. For repeats
it counts blocks fitting on the initial sheet, complete subsequent sheets
and the last group, using a triangular sum for the page numbers. This
works through the maximum count without replaying the entire run.

The adversarial test prints two-line blocks on sheets with 256 and 258
lines. From an empty sheet the state cycle has 128 or 129 steps. Odd
starting lines eventually lead into that same cycle at line two. The
test first discovers the cycle from line zero, then enters it from odd
states. Requests stop before, at and beyond the shared anchor. This
checks both sides of the prefix storage cutoff and the order in which
the leading path, whole cycles and final partial cycle are joined.

Each evaluator receives 70 queries, 246 repetitions, 36 edit batches and
21 clears. All 632 saved read replies are checked again after the jobs.
Items and summaries reject comparison, hashing, truth tests and mutation.
The audit also covers one-state printing, empty inputs, clipped blocks,
repeated writes at one position and a change to every block.

Both evaluators passed these cases. The jobs exercise turnover of recent
answers and whole-cycle counts. They do not establish behavior at the
global cache budget or cover arbitrary state graphs. Short requests that
stop before a state recurs can incur discovery work with no reusable lap.
