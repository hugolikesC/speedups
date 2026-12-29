# Grid references for an exhibit floor plan

An exhibit planner wants a spreadsheet cell for each marked point on a 100 m by 100 m drawing. The origin is the top left. Columns run to the right from A through CV, and rows run down from 1 through 100. Every square covers one metre on each axis. Points on internal grid lines belong to the square to the right or below.

Each record contains two five-digit ASCII millimetre coordinates separated by a comma, horizontal first. Both coordinates range from 00000 through 99999. For example, `26350,03720` lies 26.350 m across and 3.720 m down. Its zero-based row and column are 3 and 26. The section number is 326 and its spreadsheet reference is `AA4`.

## Two ways to label the points

The first two digits of each coordinate give whole metres. The direct calculation joins the row digits followed by the column digits and converts them to an integer. Dividing that number by 100 recovers the row and column. The final step formats the column letters and adds one to the row number.

Repeated section numbers allow the entire formatting step to be shared. Even points in different sections may share one axis. The handwritten batch version uses the two digit pairs directly as keys in separate dictionaries. It computes the letters for each encountered column and the number for each encountered row once, then joins them in input order. The dictionaries start empty on every call and hold at most 100 entries each.

This approach depends on fixed-width decimal coordinates and a rectangular grid. Small batches may have too little reuse to repay the dictionary setup. When most points occupy the same few squares, caching whole references can avoid more string concatenations.

## Synthetic points

The generator splits the seed into a starting section and a starting offset within a square. It advances the section by 101 modulo 10,000 for each distinct residue of the input position modulo k. The offset advances by 7,919 modulo 1,000,000 for every point and splits into two millimetre remainders. Each step is coprime to its modulus. This gives exactly k sections and distinct coordinates for up to 8,192 points, even when all points share one square.
