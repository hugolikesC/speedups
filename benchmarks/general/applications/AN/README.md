# Monitoring page lengths in an OCR archive

An archive viewer polls the complete text export of a scanned furniture
catalogue. An operator can use the number of pages without extracted text
and the location of the longest page to choose pages for review. Blank
text can be normal for an illustration. A long page can indicate a missed
page break. Neither observation establishes an extraction error.

One form feed (byte 12) terminates one page. Every other byte, including
a newline, counts toward its size. A page with zero bytes before its
terminator is blank. The trailing fragment is pending until a terminator
arrives. An export ending with a form feed has no extra completed page
after it. The format assumes that form feeds in the export are structural.

## Summary and joins

The six integers returned by `scan`, `merge` and each poll are, in order,

1. Number of completed pages.
2. Number of blank completed pages.
3. Largest completed page size in bytes, or zero if none.
4. First one-based page number with that size, or zero if none completed.
5. Bytes before the first form feed, or the entire length if absent.
6. Bytes after the last form feed, or the entire length if absent.

For example, `b"xy\f\fab"` gives `(2, 1, 2, 1, 2, 2)`. Appending a form
feed completes page three. Page one retains the earliest maximum and the
new reply is `(3, 1, 2, 1, 2, 0)`.

When joining fragments, the left tail extends the first page on the right.
If the right fragment has no terminator, only the pending length and
possibly the leading length grow. Otherwise the first right page may
cease to be blank or become the earliest maximum. All later right pages
keep their sizes and their numbers shift by the completed count on the
left. This reconstructs the summary of concatenation at any byte boundary,
so the merge is associative with the empty summary as identity.

## Workload and manual control

The first poll is empty. Ten pages are restored and eight more arrive
over several writes. Three writes split pages. A later correction inserts
a caption into an earlier illustration page. Each visible revision lasts
three or four polls. The seed changes the catalogue entries, page sizes,
write boundaries and poll counts.

The manual control compares each snapshot with the previous one. It
reuses the immutable reply on equality. For a verified append it searches
only the new bytes for terminators, measuring the open page from its
original start. Other changes trigger a fresh search from byte zero.
Comparison and prefix verification can read the full old snapshot.
The control retains one snapshot and six integers between requests.
A full scan splits the input and uses linear temporary space. Merging two
summaries requires only a fixed number of integer operations.

Run `python3 -B check.py` in this directory. The check uses a separate
byte-by-byte reference, both seeds, binary inputs, empty and split pages,
three-way joins, interleaved monitors and retained replies.
