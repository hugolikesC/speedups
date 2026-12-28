# Counting separators in an editable workshop log

A service desk exports work orders as plain text. A line with three hyphens separates cards. After every change the editor counts all occurrences of `b"\n---\n"`, **including overlaps**. Two separators around a blank card share a newline, so `b"\n---\n---\n"` contributes two. The search requires both line feed (LF) bytes. It adds no padding at the file ends, performs no decoding and treats a stray carriage return as an ordinary byte.

`cases(seed)` builds 960 synthetic work orders and 98 edits. The edits repair imported lines, revise fields, clear cards, move batches of up to 32 jobs between distant areas and update both ends of the file. Every cut and paste uses offsets in the current document. Splitting a damaged six-hyphen line with a single LF can restore two separators at once.

## Joining pieces

`scan` returns a tuple containing the count, the first four bytes and the last four bytes. Short pieces contribute their entire contents to each edge. To join two summaries, add their counts and count starts in the left suffix followed by the right prefix. Each side has fewer than five bytes, so every match in this window crosses the join. Every crossing match must lie inside it because it takes at most four bytes from each side.

The only nonempty proper prefix of the marker that is also a suffix is LF. Two occurrences therefore need at least nine bytes. Ordinary `bytes.count` is exact in the eight-byte join window. For a longer scan, the regular expression consumes the initial LF and checks the remaining four bytes with a lookahead. This leaves the final LF available for the next start. Each block owns at most 65,536 candidate starts and reads up to four extra bytes on the right. These extra bytes permit a match to finish without counting a start twice.

Concatenating the two prefixes and keeping the first four bytes gives the new prefix. Keeping the last four bytes of the two suffixes gives the new suffix. The result equals a scan of the concatenation, so joining is associative in document order. The empty summary `(0, b"", b"")` is a two-sided identity. These rules also cover markers divided among several tiny pieces.

## Incremental counter

`special` holds one mutable byte buffer and the last immutable answer. For a splice it subtracts matches in the removed interval with up to four bytes of unchanged context on each side. It applies the splice and adds matches in the inserted interval with the same context. These windows include every affected match and exclude matches wholly inside either unchanged side. This also handles a zero-width interval where a match crosses the cut. Edges are refreshed only if fewer than four untouched bytes remain there.

If the two windows would cover at least as many bytes as the new document, the counter scans the new buffer once. The window and document grow or shrink by the same amount. This means the counter can choose the shorter search before editing by comparing twice the old window length with the old document length.

Lookup and merging take constant work. Initialization scans and copies the document once. Local recounting examines at most the removed and inserted lengths plus 16 bytes. Buffer resizes can still move a long suffix or reallocate the whole buffer. Live state scales with the current document and holds no edit history. The scanner bounds its temporary list of matches to one block. The four-byte edges and the short-window counting rule are specific to this marker.

## Check

Run `python3 -B check.py` with Python 3.10 or newer. The check uses a separate search that advances one byte after every hit. It compares full scans, both join groupings and incremental answers, including retained results, interleaved buffers, binary data, empty edits, dense runs and starts near scan block boundaries.

For a local edit, a byte can affect the count only as LF, a hyphen or something else. The check enumerates all 6,561 combinations of those three classes in the four bytes on either side of a cut. For each combination it inserts an LF, replaces it with a hyphen and then a zero byte, and deletes that byte.

| Seed | Length changes | Jumps over 32 KiB | Full scan bytes | Counter search bytes | Suffix bytes on length changes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 93 | 24 | 8,720,883 | 108,844 | 4,257,880 |
| 2 | 92 | 24 | 8,704,986 | 110,910 | 4,234,848 |

The check derives these totals from the edits. A jump measures the distance between successive edit starts. Both search columns include initialization and exclude internal block overlap. The last column sums the lengths of unchanged suffixes whenever the buffer changes size. A flat buffer may have to move those bytes even when the counter searches only a few positions. Actual memory traffic and elapsed time depend on the implementation.
