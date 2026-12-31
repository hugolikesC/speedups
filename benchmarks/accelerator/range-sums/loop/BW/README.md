# Stitch alignment in paired knitted panels

A maker compares two triangular panels before joining them into a lined shawl. Each starts with one stitch at the tip and gains one stitch at each edge per row. Three signed measurements describe the horizontal mismatch in micrometres. The tips start an `offset` apart, the centre shifts by `drift` per row, and the stitch pitches differ by `gap`.

For row r, the signed stitch positions run from −r to r. Squaring each mismatch and adding gives a score in square micrometres. Smaller scores indicate closer alignment for equal panel sizes.

Opposite positions cancel the linear term in the squared mismatch. Their squared positions sum to r(r + 1)(2r + 1)/3 across the row. Adding the resulting cubic over all rows gives a quartic evaluated with one exact division by six.

The model assumes uniform pitch and constant drift. It ignores stretching, local tension changes and vertical misalignment.
