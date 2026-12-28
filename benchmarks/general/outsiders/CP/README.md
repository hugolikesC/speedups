# Reading rows of a stitch chart

This application uses the **line** operation of trial CP. A text chart
stores one course of stitches per line. Symbols identify worked stitches
and spaces mark blank cells. The display needs exact row bytes, including
any retained margins. It supplies zero-based row numbers in display order.

- **Ordinary** opens a rectangular chart of 216 to 263 rows at a saved
  position. Nine redraws each request eight rows. Scrolling by one to five
  rows between redraws makes the windows overlap.
- **Adverse** proofreads every row of a 72 to 96 row swatch once, from top
  to bottom. Its exporter trims blank cells on the right. Row widths vary
  as the diamond pattern widens and narrows.

These access patterns differ from repeatedly sampling the start of a log.
The viewport may open deep in a chart. The proofing pass needs nearly all
separator positions and never reopens a row.

## Exact reader

The payload is `("line", source, None, ranks)`. The result is a tuple of
byte strings or `None` for missing ranks. Only LF separates lines. A final
LF leaves a valid empty line, and an empty source has one empty line.
The reader preserves duplicate requests and uses no future request ranks.

The specialist derives a candidate stride from the first LF. It checks
every expected LF position and counts all LFs to exclude extra separators.
If both checks pass, multiplication gives the start of any line. A slice
also handles a shorter final line, including an empty one. With no LF,
only rank zero exists. All other layouts use a full LF split.

For N bytes, Q requests and R returned bytes, the verified path costs
O(N + Q + R) including discovery. The position check temporarily uses
space proportional to the number of proposed separators. Splitting can
allocate O(N) additional bytes. A single request near the beginning can
make validation wasteful, and irregular rows can incur both validation
and splitting. Every call starts from the supplied bytes.

Run `python3 -B check.py PATH_TO_TRIAL_PY` with Python 3.10 or newer.
The checks compare the four readers with a byte-by-byte decoder on both
seeds, malformed stride candidates, binary data and every placement of
LF in streams of up to six bytes.
