# When two independent fields share a bit

The verified byte dictionary can lose all reuse on four records. In a
departure report, take every combination of routes 100 and 101 with bays
2 and 3. Keep the minute and delay flag fixed. Each varying byte has
two values. Their exclusive-or also has only two values because each
field changes the same low bit. No single byte or exclusive-or of two
bytes distinguishes all four records. Changing route 101 to 102 moves
the difference to a separate bit. The four exclusive-or values then
identify the records uniquely.

This matters when a list is reordered. If every row moves to a different
value and dictionary construction fails, positional repair ends up
decoding every row again. A row cache can still reuse all four answers
after decoding.

## Controlled comparisons

Each job has eight distinct snapshots of 128 rows under one option.
Each group of four rotates by one place in either direction. Every
position changes and each snapshot contains 32 copies of every record.
The experiment varies the route and bay, two carton dimensions or two
signed samples. The following counts held separately for all three
layouts. The final two jobs insert one extra snapshot after the first.

| Input | Row occurrences | Original row cache | Improved | Compact codes |
| --- | ---: | ---: | ---: | ---: |
| Differences in separate bits | 1,024 | 4 | 4 | 4 |
| Differences in the same bit | 1,024 | 4 | 1,024 | 4 |
| Separate bits with an empty starting frame | 1,024 | 4 | 1,024 | 4 |
| One exception in an unselected byte | 1,152 | 5 | 901 | 5 |
| One exception preserving the selected pair's exclusive-or | 1,152 | 5 | 901 | 5 |

The last three columns count records reaching the answer rule. The row
cache still unpacks every occurrence. The improved method attempts a
dictionary only on first seeing the option. Even an empty starting frame
uses that opportunity. A new record that shares a key correctly fails
verification, but the dictionary is retired for the rest of the job.
The 901 inputs comprise four initial records, one repair and seven full
passes of 128 rows. On a longer stream of such permutations, one brief
exception can leave work proportional to every subsequent row.

## A bounded alternative

The single-option demonstration in `audit.py` waits for a sufficiently
large frame. For each varying column it numbers the distinct byte values
from zero, assigning just enough bits to store those numbers. It combines
the column codes in disjoint bit positions when they fit in one byte.
The two binary fields above require two bits regardless of their original
encoding. Distinct known records differ in at least one column, so they
have different codes.

An unknown value might still collide. Before gathering results, the
demonstration checks membership and reconstructs every column from the
codes. On failure it compares individual records with their proposed
matches, evaluating only exceptions and retaining the verified table for
later frames. A production version could limit repeated failed builds
and switch to raw record lookup when exceptions become common.

The extra work matters. For two selected columns and width w, successful
verification in the demonstration reads at least (2 + w) bytes of column
slices per row, plus translation, temporary integers and output assembly.
A failed frame also gets a per-record pass. The demonstration stores the
distinct raw records and can reject correlated columns whose combined
code exceeds eight bits. Rule counts alone give no elapsed performance
guarantee. This approach fits repeated independent records with expensive
answers, such as icon previews indexed by several on-off style settings.
All settings affecting an icon must be represented in its record or option.

## Correctness checks

Run `python3 -B audit.py TRIAL_MODULE IMPROVED_MODULE` with the two
inspected source paths. A separate big-endian field decoder checks the
original direct calculation, row cache and improved method. The checks
compare nested types, order, duplicates, earlier replies after later
calls and prefixes of the improved histories. Instrumented passes also
check the complete measured replies against the reference.

All 259 jobs passed, covering 45,011 row occurrences per complete pass.
They include all 225 ordered pairs of binary middle sequences of length
zero through three with repeated padding, plus 108 patterns of edits to
the first or last bytes of rows in a 17-row table. Further cases exercise
all 256 possible byte keys, overflow of that vocabulary, returning options,
empty frames, signed extremes and translation of signal extrema.
The compact-code experiment covers the 15 controlled jobs only.
