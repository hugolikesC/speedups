# Quote toggle

Every double quote (0x22) switches between outside and inside, starting
outside. Count commas (0x2C) and line feeds (0x0A) in each state. All other
bytes, including backslashes and CR, have no effect. Adjacent quotes switch
twice. Unmatched quotes are valid. There is no CSV validation.

The summary is `(final_state, outside_commas, outside_LFs, inside_commas,
inside_LFs)`, with 1 meaning inside. For example, scanning
`b'a,"b,c\nd",e\n'` returns `(0, 2, 1, 1, 1)`.

`cases(seed)["quote-toggle"]` gives `(scan, merge, documents)`. Each of four
synthetic inventory tables starts a sequence of 14 snapshots. Seeded edits
include a duplicate, insertions, deletions, quote changes and replacements
of up to 13,000 bytes. Edits can cut through fields.

## Computation

`scan` splits at quotes and counts the delimiters in odd-indexed pieces.
Subtracting from the totals gives outside counts. For concatenation,
`merge` swaps the right counts if the left ends inside, adds corresponding
counts and XORs the two final states. This accounts for either entry state
at any cut, including a cut between consecutive quotes.

`special(scan, merge).apply(data)` uses its own block calculation and the
supplied ordered merge. Each block ends at the first LF in byte positions
1,024 through 2,048 (one-based), or at 2,048 bytes or EOF if earlier.
An LF inside quotes is also a valid cut. Exact byte keys allow reuse from
the previous snapshot and earlier blocks of the current one.

On a miss, a quote-free block needs only two counts. Otherwise translation
discards irrelevant bytes and assigns each quote, comma and LF the respective
value 1, 2 or 4. In a big-endian integer the earliest event is highest.
Isolating the low bit of every byte and XORing with right shifts of 1, 2,
4, ... bytes doubles the prefix covered at each step. The resulting bits
give quote parity through each event. At a delimiter this equals its entry
state. Masking and counting bits gives inside counts, and the lowest bit
gives the final state.

For n bytes, `scan` takes O(n) time and temporary space. Merge uses a fixed
number of integer operations. With fixed block size and ordinary dictionary
costs the specialist takes expected O(n) time plus disposal of the previous
index. Peak storage is O(n + previous length). Only current blocks survive.
Every call still reads the snapshot. Shifts or widespread edits can prevent
all reuse.

## Replay

Run `python3 -B check.py` in this directory with CPython 3.10 or newer.
The checks compare both paths with a byte loop, exercise ordered splits
and block boundaries, and retain answers across revisions for seeds 1 and 2.
