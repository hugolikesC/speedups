# Foil rules on accordion-fold leaflets

A print shop makes accordion-fold leaflet proofs. Each sheet has a central panel and an equal number of panels on either side, from one to n. A coloured band covers the centre and extends independently left and right. One highlighted panel carries a locator dot. A foil rule runs from the unfolded sheet’s left edge to the dot, a fixed distance inside its panel. The shop needs the total rule length in millimetres for one proof of each design.

With k panels per side, each band offers one dot position per covered panel. Summing those choices over both extents gives (k + 1)³ designs. Reflecting the band and selected panel pairs panel indices around k. The inset stays fixed. The reference therefore sums cubes and fourth powers directly.

The model assumes equal panel widths and ignores foil waste and fold allowances. Large inputs test arithmetic beyond production quantities.
