# Covered pixels in a revised print mask

This application uses the `rejects` operation from trial D. Each byte is the opacity of a pixel in a single-channel print mask. Zero is transparent. Every nonzero value counts as one covered pixel, including a faint edge. The report counts covered positions in a horizontal band across the sheet. It does not estimate ink volume.

The mask starts at 128 pixels wide and 80 rows tall. Rectangular marks overlap on a transparent background. The two jobs start with the same generated image. Each returns nine counts in order, including the initial selection. Rows are stored consecutively, one byte per pixel.

- **Ordinary layout review** covers most of the page. Each brush stroke replaces a run on each affected scanline. Inserting space, removing a row and replacing a row with a divider also change the height. The crop shifts between reports.
- **Zoomed cleanup** follows a ten-row band. Each group corrects six to ten isolated pixels. The small selection makes a fresh byte count inexpensive, while many individual edits still require bookkeeping.

The original audit reads separate production lots in reverse order. The print jobs revisit overlapping selections and change the contents between reads. One stroke can produce several distinct edits. Each edit addresses the current byte sequence, including earlier changes in the same group.

## Specialist

`special` accepts the nonzero byte count operation with valid half-open offsets and either supported job form. It also works on byte ranges that cut through scanlines. It makes one private bytearray and keeps the transparent count in one interval. It needs only the current job and earlier state.

An edit before the interval shifts both boundaries. An edit after it leaves the count alone. For an overlap, subtract the transparent pixels in the removed intersection and add those in the patch. The surviving sides and the patch form one contiguous interval. Single-pixel replacements can update the count directly from the old and new values.

To move to the requested band, count the strips entering and leaving the interval. If the remaining scan budget is too small or the old interval is empty, count the new band directly. The budget starts at one band length and charges bytes examined by range counts. A late fallback can still pay for partial work plus the fresh scan. Copying the source, moving a suffix after a length change and handling each edit are additional costs.

Run `python3 -B check.py ./trial.py` with Python 3.10+ and a trusted copy of trial D. The check rebuilds each sequence by concatenation, sums pixel predicates and compares the complete ordered replies from all four methods. It covers both seeds, empty selections, changing lengths, boundary cuts, corrections to inserted bytes and both job formats.
