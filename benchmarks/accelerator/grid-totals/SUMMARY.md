# Follow the edges of a grid

A catalogue lets a designer vary two dimensions. A shared budget rules out some combinations. A minimum size rules out others. If the question is how many options remain, checking every pair may take far longer than working out where the limits intersect. A weighted total can use the same shortcut. For example, a print shop might want the combined area of every size it could offer.

The [grid function](../../../docs/grid.md) accepts a rectangle of integer choices, up to 48 linear inequalities and ten signed weights. It adds a polynomial through degree three over the points that pass every test. A constant one counts points. The product of the coordinates can stand for area. A negative term can represent a credit. It returns one integer. Listing the individual choices would be a different task.

## From points to edges

First replace each column by its two endpoints. The total of a cubic over consecutive rows follows from sums of powers. The [column control](control.py) does exactly that. It avoids the inner loop and still has to find the endpoints for every column.

To skip the outer loop too, follow the rules that set the two edges. An upper limit gives a line. Of all such lines, only the lowest matters at a particular column. Negating the row coordinate gives the same construction for the opposite side. The [selected implementation](solvers/BP/solver.py) sorts by slope and keeps a list of spans. A new line can remove a whole tail of earlier lines once it takes over. Integer products locate the first winning column exactly.

Each edge is then a list of straight segments with rounded heights. The total from row zero to a given height is a polynomial of degree at most four. The [earlier calculation for a rounded line](../lattice-sums/quartic/RESULTS.md) can sum that polynomial over a whole segment. At a real slice too narrow to include an integer, the two prefixes agree. Subtracting them cancels the column automatically. A separate path handles rectangles at most three rows or columns wide.

## What the comparisons show

We selected a method on 24 applications and [measured it on 24 others](RESULTS.md). On the additional 640 × 480 grids it averaged 69 and 63 microseconds in two passes. Ordinary loops took 201 and 132 times as long. The stronger column control took 14.75 and 11.24 times as long. The original construction, which examines all pairs of crossings, took about fifteen times as long. Each application-specific shortcut beat the selected general calculation at this size in both passes.

On the biggest grids, with a quadrillion columns, the selected calculation averaged 210 and 235 microseconds. We checked those results with other arithmetic, including an independent interpolation method and a grid with the axes exchanged. We did not try to measure an ordinary loop over that many points.

## What changes at launch

The [public comparison](interface/RESULTS.md) includes the cost of checking the inputs. At 100,000 columns and 120,000 rows, column arithmetic took 1,064 and 1,008 times as long in memory. Every input was checked anew. Counting a new process from launch reduced the advantage to 2.83× to 4.85×. We compared with the column method at this scale because a full scan would visit twelve billion points. At 640 × 480 the checked function was faster in memory, but the saving against column arithmetic did not cover the cost of importing the general method across all launch settings. The small 3 × 4 examples show why the size matters. A few multiplications and comparisons can finish before a general method has even worked out which rules are active.

These tests used synthetic applications on one Apple Silicon Mac. A fresh command read the same JSON and printed the exact result. The clock included imports and process exit, with separate runs for prepared and empty bytecode directories. The system could retain files in memory. Installation and generating the test inputs were outside the clock.
