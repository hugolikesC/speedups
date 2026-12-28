# Rotating station interval audit

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
two reviewed, trusted modules. The script loads both files, reports operation
counts and raises an error on a mismatch.

A work list has occupied and vacant positions. Each occupied job takes its
base duration plus the absolute position modulo five and twice the incoming
station number. The carousel then advances by the job's step or returns home.
A vacant position does nothing. A reply gives the final station plus the job
count, elapsed time and sum of completion times. An empty contribution is
`None`. Joining adjacent summaries shifts each completion on the right by
the time spent on the left, making order observable.

The oracle weights each duration by the number of jobs still to complete,
including itself. For repeated visits it sums an arithmetic progression for
each residue modulo the station count. Returning home leaves only the first
visit dependent on the initial station. These formulas cover counts through
2⁶³ − 1 without expanding the sequence. Items and summaries reject value
comparison and hashing.

- The ordinary trace uses twelve stations. Queries enter the same aligned
  boundary from different starts, then an edit removes a return home.
  Repetitions test absolute offsets, duplicate edits and different lap counts.
- The adverse trace edits one block of a thirteen-block span repeatedly.
  It then reads 1,025 other distinct spans to evict the exact reply
  before moving edits to the clipped final block. This tests whether leaving
  a shortcut repairs the old path. Further edits cross both endpoints and
  accumulate across multiple batches.

Query and repeat replies are checked immediately and after engine release.
The audit checks returned values and types, including mutator results. It
does not exhaust state graphs or trigger the larger transition cache limit.
Alternating unrelated starting states can still defeat prefix reuse.
