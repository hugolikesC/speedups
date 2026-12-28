# Testing interval reuse with a print queue

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with
trusted modules. The script loads both files, compares each engine with
an independent calculation, and raises an error on any mismatch.

A ticket uses a specified number of label rows. A query prints a slice
of the queue. A repeat prints copies of one ticket at its original index.
The incoming state is the starting slot on a sheet. The result includes
the final slot and an ordered record of each nonblank ticket's absolute
index, size, format flag, starting slot and number of completed sheets.
The oracle derives those fields from cumulative row counts. It does not
use either engine's scanner or join.

## Coverage

* Two ordinary queues mix print runs, range previews, corrections and
  clears. Duplicate writes and a format change between integer 1 and
  Boolean true test ordering and type preservation. Items and records are
  unhashable and reject equality checks. A blank printout contributes None.
* A one-state queue moves a window through 544 distinct endpoints to
  exercise cache turnover. The same endpoint then serves different cuts
  and both directions. A whole-queue request brings the clipped last
  block into play. Edits straddle a cut, touch the last item and finally
  affect every working block before a clear.
* A totals-only report checks counts through 2⁶³−1 copies using division
  of the total row count by sheet height. A separate empty queue checks
  empty requests and clearing.

Each engine receives 490 queries, 148 repeats, 106 replacements and
11 clears. The script rechecks saved answers after releasing the engines.
These checks cover selected traces. In particular, they do not force
the repetition power table to reach its storage limit. The moving window
also illustrates a potential cost of caching both sides of a range.
When endpoints keep changing, a new entry can expire before any reuse.
