# Page links in a document layout index

A print reference collection has links from its index to pages in several
manuals. Each link has its own ten-digit source number. Two links can point
to the same passage, and the preview shows only the destination.

The input is printable ASCII bytes. After the source number and separator
come a four-digit inclusive page range, a two-digit volume from 01 to 99,
and a project and section written as lowercase words with hyphens. Pages
start at 1. For example, the following link points to pages 7 through 9 in
volume 14.

```text
0000000042|0007-0009|14|reports/body-text
```

The prepared value is `0007-0009|14|reports/body-text`. The rendered line
is 72 ASCII columns wide.

```text
Vol. XIV  Reports / Body Text .................................. pp. 7-9
```

## Formatting a link

The heading uses a Roman volume number and title case. When it exceeds
54 columns, the formatter keeps whole words within 51 columns and adds
three dots. This fixed limit keeps the same heading consistent across
different page ranges. A single page uses `p.` and a range uses `pp.`,
with leading zeros removed in both cases.

The heading occupies a 56-column cell and the pages a 16-column cell.
Padding the first on the right and the second on the left creates one
continuous dotted leader. Even the longest allowed heading and page
range leave space for at least three leader dots and a space at each end.

## Reuse within one request

The direct version extracts each destination and formats both cells.
The batch version looks up the complete destination first. On a miss it
looks up the heading by volume and path, and the page cell by range.
The fixed cell widths allow either piece to be reused independently.
Even when every destination differs, links to different pages in one
section share a heading, and unrelated volumes can share a page range.

All three dictionaries start empty. They hold one entry per distinct
destination, heading key and page span respectively. Results are appended
in input order. On small jobs or when all three sets of keys have little
repetition, slicing, hashing and storing the cells can cost more than
formatting them directly.

## Example data

The generator walks a shelf of 32 volumes with 256 pages each. The step
of 173 is coprime to 8192, so every volume and starting page pair is
distinct before the walk repeats. Page ranges stop at section boundaries.
For a fixed seed, link number `i` in zero-based input order selects target
`i % k` from this walk. Each source number advances independently, so the
records remain distinct even with a single target.
