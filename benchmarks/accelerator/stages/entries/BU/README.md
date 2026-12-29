# Drawing sheet labels for annotation pixels

An editor stores a pixel art mural as 128 rows of 128 square tiles. The
print layout uses one sheet per tile. Each annotation points to a pixel,
but a print index needs the sheet label beside every annotation, in the
original order.

Tiles are stored in row order, with 256 by 256 pixels per tile. A pixel
address counts from zero. Its low byte is the local horizontal coordinate
and the next byte is the local vertical coordinate. Removing both bytes
leaves the sheet number. Columns use spreadsheet letters A through DX
and rows run from 1 through 128.

For example, address 52111365 is pixel 10245 of sheet 795. The pixel is
at local coordinates (5, 40). The sheet is at zero-based column 27 and
row 6, so the print index displays AB7. Every other pixel of this sheet
has the same label.

## Synthetic inputs

The seed supplies starting positions for sheets and local pixels. The
sheet selection steps by 509 modulo 16384 using the position modulo k.
The local pixel steps by 1237 modulo 65536 using the full position.
Both strides are odd and therefore coprime to their respective powers
of two. The first k steps of the sheet stride select distinct sheets.
Cycling through those k choices repeats a sheet every k positions.
The local pixel stride has period 65536, so even a batch of 8192
annotations on one sheet has no repeated pixel offsets.

## First batch

The direct path extracts the sheet number and formats its label for
each annotation. Sharing that label avoids repeated letter conversion,
decimal formatting and string concatenation.

If the first and last sheets agree, the batch path checks every address
before repeating one label. If the batch spans several sheets, the
mapper splits each address into column and row indices. Each visited
column gets its letters and 128 label slots. Row number strings are shared
across columns. A slot is filled on its first visit. Even if all sheet
numbers differ, many labels can share a column or row.

The tables last for one call. Beyond the output and its construction
list, space covers two arrays of 128 entries, another 128 slots per
visited column, and the strings created for visited rows, columns and
sheets. A late change of sheet can cause almost two scans. A short list
spread across many columns may spend more on setup than it saves in
formatting.

Run `python3 -B -bb check.py` to verify the generator, examples, mixed
batches, repeated addresses and every sheet against a separate conversion.
