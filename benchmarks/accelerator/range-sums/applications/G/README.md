# Matboard for a photo frame catalogue

A framing shop makes one display sample of every compatible double mat. How much matboard stays in the finished frames?

The first index selects the outside size shared by both sheets. For size i, the top opening has index j from zero through i. The lower opening has index k from zero through j. Each size step increases both dimensions by the same even number of millimetres. Even at equal indices, the design leaves a visible strip of lower mat around the photo and a border inside the frame.

For each sheet, subtract its opening area from its outside area and multiply by its thickness. The total is in cubic millimetres. The seed varies dimensions, margins and thicknesses. Straight cuts are assumed. The calculation excludes offcuts, bevels, glass and frame moulding.
