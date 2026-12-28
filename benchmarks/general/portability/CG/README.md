# Placing scanned pages in a print queue

A print service receives page tickets from scanners with different resolutions and routes them to printers with different sheet sizes and margins. Each ticket specifies one sheet face. The task places the full raster in printer dots before clipping. The input contains geometry only.

## Ticket format

Each batch from `cases(seed)` contains 320 to 416 rows and an empty request tuple. A row has 16 integer fields. Positions start at zero.

| Positions | Meaning |
| --- | --- |
| 0, 1 | Scan width and height in pixels |
| 2, 3 | Horizontal and vertical scan resolution in pixels per inch |
| 4, 5 | Sheet width and height in printer dots |
| 6 | Printer dots per inch, equal on both axes |
| 7 through 10 | Unprintable margins in dots, ordered left, top, right, bottom |
| 11 | Binding allowance on neither axis (0), the left or right edge (1), or the top or bottom edge (2) |
| 12 | Extra binding margin in dots |
| 13 | Front (0) or back (1) |
| 14 | Keep upright (0), rotate clockwise 90 degrees (1), or choose automatically (2) |
| 15 | Actual size (0), shrink only (1), or fit with enlargement allowed (2) |

Dimensions and resolutions are positive. Margins are nonnegative and must leave a positive rectangle. Add the binding margin on the left or top of a front face and on the right or bottom of a back face. Each face uses its own top-left origin with positive axes right and down.

## Placement

`compute(row)` returns six integers giving clockwise quarter turns, left and top coordinates, raster width and height, and a clipping mask. Automatic rotation chooses the larger available uniform fit scale on physical dimensions, keeping the page upright on ties. This aligns the longer axes before applying the requested sizing policy. Shrink only caps the fit scale at one.

Round each final dimension down to whole dots, with a minimum of one. Center by adding half the remaining space on each axis, rounded toward negative infinity. Actual size can produce negative coordinates. Mask bit 0 indicates horizontal overflow and bit 1 vertical overflow. The service does not resample pixels or choose page breaks.

## Batches and checks

Ordinary batches contain documents of 3 to 17 pages, with a possible shorter final document. Scan and printer settings persist within a document. Inserts can change orientation, automatic cropping can change dimensions, and duplex runs alternate faces. The adverse batch consists of independently configured, automatically cropped single pages.

`special(rows, requests)` compares complete tickets with the last two distinct tickets in the current call, so consecutive pages or alternating faces can share placements. It recomputes on a miss. Work is linear in pages. The two saved placements take constant space. A list of results is converted to the final ordered tuple.

Run `python3 -B check.py` from this directory on Python 3.10 or newer. The checks compare exact types and values against rational arithmetic, including odd overflow, nonsquare scan pixels, orientation ties and one-dot limits.
