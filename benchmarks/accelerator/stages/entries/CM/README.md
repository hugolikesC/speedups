# Locate proof differences on folded book sheets

A proof comparison tool reports changed pixels in a stack of page thumbnails. The print desk needs the section, sheet, face and half of the sheet for each mark. The results stay in the order of the marks, so the viewer can attach each label to its original pixel.

Each thumbnail has 512 columns and 768 rows. The thumbnails follow reading order in a single array with no padding. An address counts pixels from zero. Dividing by 393,216 and dropping the remainder gives the page index. Many different pixels can point to one page.

## From page to printed sheet

Each section contains sixteen pages on four nested sheets folded down the middle. Sheets are numbered from the outside in. Left and right describe the face as viewed upright. The layout starts on a right-hand page and includes any blanks needed to complete a section.

| Sheet | Front left | Front right | Back left | Back right |
| --- | --- | --- | --- | --- |
| 1 | 16 | 1 | 2 | 15 |
| 2 | 14 | 3 | 4 | 13 |
| 3 | 12 | 5 | 6 | 11 |
| 4 | 10 | 7 | 8 | 9 |

For example, pixel 2,752,529 is 17 pixels into the eighth page. Its zero-based page index is 7. The printed label is **Section 1, sheet 4, back left**. In each section the distance to the nearer end determines the sheet and face. Even page numbers in the table occupy the left half.

## Reuse within one request

The direct calculation renders the complete label for each pixel. The batch version remembers the label for each page it visits. When a new page appears, its section number selects a reusable heading and its position within that section selects one of sixteen possible placement descriptions. Both parts are formatted only when needed. Even marks on different pages can share a heading or a placement.

Each request starts with empty tables. Beyond the ordered output, storage grows with the distinct pages and sections visited, plus sixteen placement slots. For a few marks, or for isolated marks scattered across separate sections, the extra lookups and allocations may cost more than formatting each label directly.

## Synthetic marks

The seed selects the first page and a starting pixel within a thumbnail. Marks cycle through the selected pages. The pixel offset advances by 511 with wraparound on every mark. Since 511 shares no factor with 393,216, offsets stay distinct through the full test range. The checks reconstruct the left and right page pairs on each physical sheet and compare both implementations against them.
