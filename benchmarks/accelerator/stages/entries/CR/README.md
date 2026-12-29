# How much text fits in a print section?

A print queue lists sections by job and section number. An editor reviewing a proof wants to see the width of each text column, the number of whole lines it can hold and the space left below the last line. Many sections use the same page layout.

## Example

`0000000001.0001|612 54 54 2 18|792 54 54 12`

The first 16 bytes identify the job and section, including the first separator. Preparation removes that tag and decodes the remaining ASCII as a layout string. Its first group gives the page width, inner and outer margins, column count and gap. Its second gives the page height, top and bottom margins and line pitch. All distances are in points.

The two side margins leave 504 points. Subtracting one 18-point gap leaves 486 points for two equal columns. The top and bottom margins leave 684 points, exactly 57 complete lines at 12 points each. The proof shows

`2 columns 243.0 pt wide, 18 pt apart. 57 lines per column at 12 pt, 0 pt spare.`

The calculation assumes equal columns, a fixed line pitch and a clear rectangular text area. Each line occupies one full pitch. Margins already exclude headers and footers. The display rounds multiple-column widths to the nearest tenth of a point. Actual copy fit also depends on line breaks and paragraph spacing.

## Reuse within a batch

The direct calculation parses and formats the layout for every section. With a recurring layout, storing its description can save both steps. The batch version uses the ASCII bytes after the tag as an equivalent key, so it can skip decoding. On a miss it splits the layout and looks up each axis separately. Changing the line pitch leaves the column widths intact. Changing the column count leaves the available lines per column intact. These smaller lookups can help even if every complete layout differs.

The dictionaries start empty and store one entry per distinct layout, horizontal group or vertical group. The output holds one reference per input in the original order. Small jobs or layouts with little overlap on either axis can spend more on slicing, hashing and storage than they save in parsing and formatting.

## Synthetic proofs

The generator varies seven choices with four options each. An odd stride cycles through all 16,384 combinations because the cycle length is a power of two. Each choice appears in the layout fields. The first requested styles are therefore distinct, and the generator repeats them in order while advancing the section number. The batch implementation accepts arbitrary record order and uses only the export format.
