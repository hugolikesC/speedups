# Audit of editable text previews

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
two trusted source files. The script exits on an exception or mismatch.

The preview tracks the cursor column. A character advances one cell, a tab
advances to the next four-column stop, and a newline starts a new line.
Reaching the right margin also starts a line. Each answer reports the final
column, length, number of line breaks, sum of their one-based positions, and
the first and last 128 cursor events. Events retain absolute source offsets.

Joining adjacent previews shifts the right break positions by the length
of the left preview. Reversing the operands can change the answer. Input
items and contributions are immutable, unhashable objects that reject
comparisons. The oracle walks ordinary text directly. For repetition it
derives break positions as an arithmetic progression, including the first
tab from an unaligned column. It never expands an enormous string.

## Checks

* Two ordinary streams edit a tabular display and revisit nearby selections.
* A 113-character buffer with five-character blocks starts with a coarse
  whole-buffer read. Edits move between distant blocks before the next
  repair. Subsequent checks vary the incoming column, edit across block
  boundaries, overwrite one position several times and touch the clipped
  last block.
* Different starting columns traverse the same cycle. The test fills the
  repetition cache, changes the repeated character into a tab, probes both
  sides of cycle closure, fills the exact reply cache, and revisits counts
  up to 2⁶³ − 1. Empty input and zero-length operations are also covered.

Each implementation received 326 queries, 138 repetitions, 52 replacement
batches and 9 clears. All 525 calls matched per implementation, including
types and order. All 928 saved replies matched again after the runs.

## Remaining limitation

The candidate keeps intermediate prefix contributions. For a 128-step
cycle, the first-event tuples alone contain 1 + 2 + … + 128 = 8,256 event
references along one path. That is a logical count from the representation.
An entry budget does not bound the bytes inside each contribution. Paths
from different starting columns may retain separate prefixes. These tests
cover the stated streams and make no general correctness guarantee.
