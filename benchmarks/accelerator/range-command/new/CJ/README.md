# Checking a scale model price grid

A workshop exports one quote per rectangular model base and backdrop choice. The grid total in cents lets staff check an import. Base dimensions run from one to n tiles, with width at most length to avoid rotated duplicates. A backdrop covers any nonempty continuous span along two adjacent edges. Each quote includes mounting, a price per base tile and a price per backdrop panel. Panels each cover one tile edge.

For sides x and y, let m be their sum. There are m(m+1)/2 spans with combined length m(m+1)(m+2)/6. Both totals and the base area are symmetric. Adding the diagonal to the full square of dimensions and halving counts each allowed pair once. Summing powers through degree four gives the factored integer formula.

The calculation uses a fixed number of operations. It assumes uniform prices and no corner surcharge. An independent check uses finite differences from eight small grids to verify the result at n equal to one trillion.
