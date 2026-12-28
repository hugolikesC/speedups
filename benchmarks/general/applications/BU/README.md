# Search results for a document archive

An archive browser displays the first 20 matching product manuals as search
scores arrive. A document's position in the archive is its permanent integer
ID. Higher scores come first, with smaller IDs first for equal scores.
Each refresh returns the entire page, even while some partitions are still
reporting.

## Synthetic searches

`cases(seed)` returns one job with the initial scores, page size and a tuple
of batches. There are 4,096 manuals. Each has two distinct title terms from
a vocabulary of twelve, an edition bonus of zero to four and a body hit count
for each term. Title terms have four to eleven body hits and other terms
have zero to three. Only scores and updates enter the ranking job.

A search selects two distinct terms. The provisional score is 24 points
per title match plus the edition bonus if the title matches either term.
The final score adds both body hit counts. The archive reports final scores
in four partitions of 1,024 documents in a varying order. An empty refresh
follows the second partition. Each subsequent search replaces every score
with the new provisional score before partition updates begin.

Six searches give five full replacements, 24 partition updates and six
empty refreshes. Each batch contains distinct IDs and absolute scores.
The display updates once per batch, with no intermediate pages.

## Manual implementation

`special(initial, k)` copies the scores. Its `apply(batch)` method sees only
the next batch. For short pages it partitions the score array into blocks
of 64 IDs and caches each block's maximum. A partial update invalidates
the touched blocks. A full replacement discards every cached maximum.

After refreshing missing maxima, the method builds a temporary heap ordered
by descending block maximum and then ascending block position. The first
occurrence of that maximum inside the winning block is the next ID. All
IDs in an earlier block precede all IDs in a later block, so both levels
resolve ties consistently. The method copies a winning block on first use
and marks selected entries below the minimum legal score in that copy.
Only that block needs a new heap key. The stored scores and earlier pages
remain intact.

For n scores, m replacements, B blocks and d invalidated blocks, a short
page costs O(m + B + 64d + k(64 + log B)) operations. Initial setup copies
n scores, and the first page needs all B maxima. Working storage is linear
in n. An empty refresh after the first page reuses the immutable reply.
For k equal to one a maximum search suffices. A page covering at least one
eighth of the archive uses a stable full sort to avoid repeated block scans.
The block size and cutoff are heuristics. Scattered updates can invalidate
most blocks, and the sentinel assumes scores between minus and plus one
trillion inclusive.

Run `python3 -B check.py` with Python 3.10 or later. It uses a fresh stable
sort after each batch and checks ties, partial blocks, full replacements,
large pages, independent instances and retained results.
