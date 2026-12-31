# Weft for a stepped tapestry

Row `i` contains blocks numbered from zero through `i`. Each needs `a + b*i` passes. Let `c + d*j` include one straight run and one turn in block `j`. Subtract one turn from the paired tails to obtain `e`, since the last pass has no turn.

The average block index is `i/2`. The row therefore uses `(i+1)*((a+b*i)*(c+d*i/2)+e)` millimetres. Write `N = n*(n+1)`. Over the first `n` rows, the sums of `i+1`, `i*(i+1)` and `i*i*(i+1)` are respectively `N/2`, `N*(n-1)/3` and `N*(n-1)*(3*n-2)/12`. These identities follow by expanding the products and summing the first three powers of the row index. Substitution gives one exact division by 24, even for an empty motif.

The specialist reads the swatch measurements from the expression and assumes this triangular layout and expression structure. It takes a fixed number of integer operations as the row count grows. The checker verifies huge motifs by finite differences and independently by reflecting the triangle across its diagonal.
