# Carton label wrap proofs

A print operator fills a 3 by 4 proof sheet with the twelve cartons that need the most extra label width. The ordinary job revises 2 to 8 slots of a 240-carton manifest between proofs. A revision can restore the same label. The operator occasionally adjusts a template. The adverse job imports a fresh manifest of 192 to 288 cartons and several template presets for each proof, with occasional identical copies. Both jobs have 24 frames.

## How labels are ranked

Widths use tenths of a millimetre. Each integer item has a die number from 0 to 7 in the lowest three bits and a logo flag in bit 3. Starting at bit 4, five successive bytes hold five positive text block widths in print order. The blocks cannot split or change order. Consecutive blocks on a line have a 1.5 mm gap.

For die d the fields are `strip_d` for positive strip width, `rows_d` for two or three lines, and `logo_d` for space reserved across all lines on marked labels. The reservation ranges from zero to the strip width. Only fields used by the manifest are required. Every frame first applies all settings together.

The score is the smallest possible width of the longest line minus usable strip width. The postprocessing step rounds positive deficits up to whole 2 mm stock increments and gives every fitting layout zero. For example, five 10 mm blocks on two lines require 33 mm. On a 33 mm strip with a 9 mm logo they need five increments. Ties go to earlier positions in the current manifest. Identical labels on two cartons occupy distinct positions.

## Exact shortcuts

For two lines, compare the first pair of blocks with the last pair. Adding the middle block to the narrower pair gives the better of the two central breaks. A break inside the narrower pair only lengthens the opposite line. A break inside the wider pair can help only if that pair still sets the maximum. For three lines the six legal choices consist of a triple or two disjoint pairs with the remaining blocks alone. Each layout must also accommodate the widest single block.

The specialist keeps two kinds of results for one job.

* The minimum width depends on the text widths and line count. Different dies can share it. Editing the strip width leaves this calculation valid.
* The final band for an item depends on its die and logo settings only through line count and usable width. Each of the sixteen die and logo combinations has a separate table. After a batch, the specialist clears a table only if this pair of values changed. Equal increases in strip and logo widths preserve the marked labels' entries.

The first frame uses the caches throughout. When more than three quarters of positions using the caches need new measurements, the next frame uses them only for its first 32 positions or the whole frame if shorter. The rest use the same arithmetic directly. This sampling rule can miss reuse concentrated late in a frame. It only affects how much work gets saved.

A scan collects positive bands in lists of positions. Only distinct occupied bands need sorting. Each list already has the correct tie order. If fewer than twelve positions score positively, the first twelve positions contain enough zeros to finish the sheet. This works because all positives have then been selected. Every frame rebuilds positions even when its label measurements recur.

## Costs and transfer

Setup creates the field map and empty tables. Each settings batch compares at most sixteen effective layouts. Clearing a table releases its entries, with total removals bounded by insertions. For n items and b occupied positive bands, expected frame work with dictionary lookups is O(n + b log b) plus field updates and table disposal. Storage covers cached entries, the current frame and saved replies. Each cached table entry originates in an admitted position, bounding total cache storage by the job's item count.

A reusable runtime could let a pure calculation expose a separately keyed intermediate result and a small tuple of effective settings for each group. Comparing that tuple once per batch avoids discarding work after offsetting edits. A runtime needs an exact dependency rule for this step. Seeing equal output on a few examples cannot establish it.

## Checks

Run `python3 -B check.py`. The check enumerates legal line breaks, compares complete answers with stable full sorting, and tests a hand-calculated manifest, changed order, ties, cache turnover and return to repeated work.

On seeds 1 and 2 the ordinary jobs each supplied 5,760 positions. Direct scoring measures all 5,760. The check confirms that neither job crosses the sampling threshold, so the specialist measures exactly the 231 and 240 distinct text and line-count combinations respectively. The adverse jobs have 5,086 distinct combinations in 5,566 positions and 5,179 in 5,649. These adverse counts describe input diversity. Bypassing the cache can cause additional measurements, and all jobs still pay for the position scan.
