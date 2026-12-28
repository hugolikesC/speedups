# Previewing a page of a document archive

A viewer labels each page with the first and last complete title fields visible in that page. It can display the range as soon as the first page arrives. Five successive snapshots show a single 32 KiB buffer as the reader pages through an uncompressed archive of synthetic printing reports. The starting byte varies with the seed. Adjacent pages overlap by 256 bytes for context, so most of the buffer changes with each turn. The reader receives only the bytes.

## Byte offsets

The flat export reserves the literal tags `<title>` and `</title>`. Fields do not nest. A page can start halfway through one field and finish inside another. All offsets point to the first byte of a marker, with zero at the start of this page. A missing offset is −1.

The answer contains the length, the first and last seven bytes or all available bytes, and two triples.

- The forward triple holds the first opening tag, the first closing tag and the first closing tag after that opening.
- The backward triple holds the last closing tag, the last opening tag and the last opening tag before that closing.

For a forward triple `(a, b, c)` with `c >= 0`, the first title is `data[a + 7:c]`. For a backward triple `(d, e, f)` with `f >= 0`, the last is `data[f + 7:d]`. These literal matching rules also define the result for arbitrary binary and malformed input. They do not validate markup, interpret escapes or decode text.

## Implementation

The manual reader calls the direct scanner on each page. Native byte searches work from both ends and can stop after encountering nearby titles, including on the first request. A partial field can require another search. Missing markers can require reading the whole page. The reader keeps no old pages or index.

To merge two summaries, shift right-hand offsets by the left length and check the join for a split marker. Seven bytes per edge suffice because the longer tag has eight bytes. Only the first byte of either tag is a less-than sign, so two markers cannot overlap. In either direction, a pair beginning in the first piece can end in that piece, at the join or at the first suitable tag in the next piece. A start at the join pairs only with a later tag. Otherwise the next piece supplies the pair. This reconstructs the exact scan of the concatenation and makes merging associative.

Run `python3 -B check.py` with Python 3.10 or later. The reference lists every tag with a regular expression and checks literal offsets, retained answers and splits inside tags.
