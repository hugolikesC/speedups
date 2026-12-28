# Sizing the last margin note frame

A catalog compositor needs the number of pending note lines at the end of each page range. It uses that number to size a closing frame. Every column brings new one-line references and a known number of empty rows in the margin. The compositor fills those rows from the queue, carries up to 24 lines forward and sends any excess to a separate endnote stream. Empty space expires at the end of the column.

The state is the pending count from 0 through 24. A byte stores new references in its high four bits and available rows in its low four bits. Each count ranges from 0 through 15. The transition adds the difference to the state and clips the result to the interval from 0 to 24. No byte forces a fixed result for every input.

For example, three columns with no new notes and eight free rows each clear even a full queue. A fourth column adding nine notes with three free rows leaves six pending. The byte sequence is `08 08 08 93` in hexadecimal.

## Inputs

`cases(seed)` returns one table with 256 rows of 25 bytes and a batch of 48 independent ranges. Each range starts with the carry from earlier pages, which can be zero. The generator chooses 22 to 40 groups of 16 two-column pages. Runs of 4 to 20 pages share a prose, table or illustration layout, with the last run trimmed to fit. Annotation density varies by range, and counts vary by column.

## Manual solution

`special` recovers each signed change by adding the two endpoint outputs of its table row and subtracting 24. It scans each history backward without copying it.

Consider the suffix already scanned. Let T be its total change. Let L and H be the smallest and largest running sums seen in that backward scan, including zero. Until the result becomes constant, an incoming count x leaves as x + T clipped between H and 24 + L.

Prepending a column changes T. The possible sums now range from T to T + 24. Clip them to the old output interval. This works because the old formula already gives its endpoint values for inputs outside the range from 0 to 24.

If T reaches or exceeds the old upper bound, return that bound. If T + 24 reaches or falls below the old lower bound, return the lower bound. In either case every possible earlier state gives the same answer. Otherwise update the extremes and continue. If the scan reaches the beginning, clip the initial count plus T to the final interval.

Decoding costs one pass over the table rows per nonempty batch. Storage beyond the replies is one signed change per row and a few integers. Alternating small changes can require reading the entire history. This method assumes clipped addition and interchangeable note lines. It gives no note identities, overflow totals or intermediate page layouts.

Run `python3 -B -bb check.py` with the Python 3.10+ standard library. It compares results to forward table replay and checks all single transitions against explicit queue accounting. It also tests all 25 starts on one history for each of the 4,900 possible triples of L, H and T with H minus L below 24.
