# Mass of a stepped tile display

A model maker builds a triangular display from hollow tiles. Each row gains one stack. Counting both coordinates from zero, the stack at row r and column c contains r + c + 1 tiles. The top tile has no ballast. Each successive layer down carries one more metal insert per tile to concentrate weight near the base.

The seed selects the mass of an empty tile and one insert in whole grams. A stack of height h uses h(h − 1)/2 inserts. Summing across the stacks in row r gives (r + 1)(3r + 2)/2 tiles and r(r + 1)(7r + 5)/6 inserts. The specialist sums those polynomials exactly.

An independent check reflects the triangle across its diagonal. The model assumes uniform components and unlimited insert capacity. Very large row counts exercise integer arithmetic beyond practical display sizes.
