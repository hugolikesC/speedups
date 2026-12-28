# Photo library pixels and portrait count

A catalog inspector shows the total pixel count and number of portrait
images for a selected album. Each refresh supplies the complete dimension
index as bytes. Every four bytes encode a width followed by a height, both
unsigned 16-bit little-endian integers in the displayed orientation. A zero
dimension means the size is unknown. It adds neither pixels nor a portrait.
A square image counts toward pixels only.

## Snapshots

`cases(seed)` creates 32 snapshots. The first contains 1,536 to 2,047
photos, including some pending sizes. Ordinary updates change one to four
entries through cropping, rotation or resolution of missing dimensions.
Small imports and removals change the length. On updates 10 and 23 after
the initial snapshot, a folder rescan replaces a contiguous range covering
roughly 33% to 58% of the entries. No operation list or
edit offsets reach the inspector.

## Summary and joins

`scan(data)` returns the byte length, the first and last three bytes
(or all available bytes) and an eight-integer tuple. Each successive pair
holds pixel and portrait totals for four-byte records starting at offsets
congruent to 0, 1, 2 or 3 modulo four. The first pair is the album result.
For example, a 2 by 3 image followed by a 5 by 4 image contributes 26
pixels and one portrait. A trailing partial record waits for its remaining
bytes before contributing to that pair.

For phase p and a left part of n bytes, the right part starts counting
at phase q equal to (p − n) modulo four. `merge` adds those two pairs.
If q is nonzero, one more record can cross the cut. It needs the last
4 − q bytes from the left and the first q from the right. The saved edges
supply it when both parts are long enough. These three groups cover each
complete record once, so grouping the joins cannot change the answer.

## Online implementation

`special()` returns an inspector with an `apply(data)` method. It keeps
the preceding bytes and reply. Small appends and truncations require
updating only the windows gained or lost at the end. Otherwise a bytewise
exclusive OR on the shared length identifies changed bytes. A translation
maps differences to zero or one. Combining flags shifted by one and then
two byte positions marks each affected four-byte window once. The
inspector subtracts its old contribution and adds the replacement. Windows
present on only one side of a length change are handled separately.

A short input or more affected windows than one sixteenth of the new byte
length triggers a full scan. The cutoff is a heuristic. A small insertion
near the front can shift most windows. Comparisons and change discovery
can still require linear work. Full scans take linear time. Scans and
updates use at most linear temporary space. Summaries have constant size
and joins take constant time.

Run `python3 -B check.py` here with Python 3.10 or later. It checks both
seeds, arbitrary binary edits, unaligned splits, both join orders and
saved replies from two interleaved inspectors against a separate byte
decoder.
