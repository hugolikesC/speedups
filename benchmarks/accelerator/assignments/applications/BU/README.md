# Numbering the outer sheet of each booklet section

A printer nests folded sheets into equal sections and binds the sections in order. Each sheet carries four pages. A tick advances to the next section’s outer sheet. The state holds its one-based sheet number in the print run, the sheets per section and four page numbers, left then right on each face.

For a sixteen-page section, the front shows 16 and 1 and the back shows 2 and 15. The next outer sheet is sheet 5. Its first page follows the old last page. The simultaneous front assignment preserves that old number while advancing the last page. The back uses the new pair.

After t ticks the sheet number grows by t times the section size and the last page by four times that amount. Every coefficient fits in 52 magnitude bits through 10^15 ticks. The model assumes continuous numbering, fixed binding orientation and no inserts.
