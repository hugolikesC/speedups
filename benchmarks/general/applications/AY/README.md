# Latest editions in a manual archive

A document archive shows the k most recently published manuals. A
manual's position in the initial tuple is its permanent ID. Its score
is the publication minute of the current edition relative to the start
of the week. Older editions can have negative scores. A shared release
minute is common, so smaller IDs come first on ties.

Each poll supplies a tuple of distinct IDs paired with replacement
scores. Apply all replacements before returning the next page as a
tuple of IDs. A withdrawal can move a manual to an earlier publication
minute. Empty polls and confirmations of unchanged scores are valid.

For example, suppose IDs 0 through 3 have scores 41, 51, 51 and 12,
and all other manuals are older. The first two IDs are 1 and 2. After
the batch ((1, 40), (3, 51), (0, 51)), the page is (0, 2). Three
manuals now share minute 51.

## Workload

The synthetic archive has 96 to 148 product series with 28 manuals
each. Most start at a shared edition date within their series. Some
have later amendments. The page size is 20, 25, 40 or 50.

There are eight polls per day for five days. At opening and closing,
one to four series publish groups of revised manuals. A review poll
follows each release and may repeat a notice or restore a previous
edition. Four daytime polls cover individual amendments, including an
empty lunch poll. Each poll produces a full page.

## Manual implementation

The index stores publication minutes in ascending order. A dictionary
maps each minute to its sorted list of IDs. A replacement removes the
ID from the old list and inserts it into the new one. Binary search
locates each position. Empty lists also lose their minute in the index.
Batches touching at least a quarter of the archive rebuild the index
from the updated scores to limit repeated list shifts.

Reading the minutes in reverse and each ID list forward gives the
required order. If every actual change stays strictly below the
previous page's last score, the saved tuple is still valid. A change
at the boundary can alter a tie and triggers a fresh page.

For N manuals and D distinct minutes, setup and rebuilding take
O(N + D log D) expected work and O(N) storage. Small edits can still
move O(N) list entries each, especially in a large release with many
ties. Constructing a new page costs O(k). The archive holds only the
latest page and never edits an earlier reply.

Run `python3 -B check.py` with Python 3.10 or later. The checks use a
stable full sort after every poll on both seeds and additional inputs.
They exercise separate instances, retained replies, ties, score limits,
full replacement and page sizes from one to the whole archive.
