# Page registration on a label roll

A printer feeds paper in whole dots. The distance between successive label tops, including the gap, can include a fraction of a dot. The simulation measures all distances in quarter-dots. Its three fields locate the next label top and the next printed image on the roll and accumulate the signed offsets of pages already printed.

One tick prints one page. The image position minus the label position enters the total before either position advances. A positive offset means the image starts farther down the roll. Dividing the total by the page count would give the mean offset.

Each two-page or four-page feed sequence covers exactly the corresponding stock distance. The initial offset therefore returns after each sequence, even though feed order affects the total. Positions, totals and the coefficients of repeated transformations grow at most linearly. The model assumes constant stock spacing and excludes slipping, missed feeds and sensor corrections.
