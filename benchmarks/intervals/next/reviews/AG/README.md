# Checking an editable print layout

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
the two reviewed sources in that order. A discrepancy raises an exception
with the stream, operation number and implementation. A successful run
prints the operation counts and rechecks retained replies from both engines.

## Independent expected results

A template contains runs of cells with a width and a shade. The current
state is the column of the print head. A zero-width marker prints nothing.
A line break fills the remainder of a line and returns to column zero.
Each report includes the total width, ink, first moment of ink along the
strip, number of completed lines, and the first and last line endings.
Each ending identifies the absolute template position and a Boolean flag
for whether it coincides with the end of that run.

The scanner processes runs arithmetically. Joining reports shifts the
right moment by the left width times the right ink, so order matters.
Items and reports are immutable objects that reject comparison, hashing
and truth tests. The empty contribution is None.

The range oracle expands runs into cells and samples the line endings
directly. For repetition the strip is uniform. Its moment is the shade
times the sum of positions from zero through the final cell. Division
gives the line count, and each ending belongs to the original template
position. These formulas also work at the maximum repetition count.
Neither oracle uses the scanner, join or the other evaluator's answer.

## Coverage and limits

The ordinary stream revises a small group of runs while previewing the
full template and nearby excerpts. The stress streams target four risks.

* More than four incoming columns compete for cached sides of a window.
* Repeated runs reach 13 states at each of 85 positions, enough to challenge
  the limit on stored power lists. An edit must retire the right position.
* After a one-position refinement, repeated requests displace the exact
  reply. Several edit batches touch both that position and a neighbor
  before the next whole query. Reusing a stale side would lose the edit.
* Short reads intervene before tree repairs. The final leaf is clipped.
  Silent markers and forced line breaks test changes to the outgoing state.

The two evaluators each receive 175 queries, 416 repetitions, 44 edit batches
and six clears. Checks include empty input, duplicate edits, exact nested
types and 1,182 retained replies across the two evaluators. All checked
answers matched. The tests do not establish correctness for arbitrary
transition systems. In particular, the line breaks collapse states in one
step, so long transient chains remain untested. Frequent changes of incoming
state can also cause repeated suffix scans even when the answers are correct.
