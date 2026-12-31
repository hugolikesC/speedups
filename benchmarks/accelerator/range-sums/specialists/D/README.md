# Paper area for square gatefold proofs

Each larger square admits one more flap size. The specialist reads the
number of squares `n` from the bounds and the initial blank height `h`,
width `w` and flap increment `p` from the expression. It assumes the
gatefold generator's layout and nesting rules.

Row `i` contains `i+1` blanks of height `h + 2*p*i`. Widths progress
evenly from `w + 2*p*i` to `w + 4*p*i`. Their mean is `w + 3*p*i`.
Multiplying count, height and mean width gives a cubic in `i`.

Across the rows, the blank count is `n*(n+1)/2`. Weighting each row
index by its blank count gives a sum of `n*(n+1)*(n-1)/3`. For squared
indices this sum is `n*(n+1)*(n-1)*(3*n-2)/12`. Substitution gives the
formula in `specialist.py` with one exact division. The operation count
is fixed and integer sizes grow with the result.

Run `python3 -IBS -bb check.py path/to/workload.py`. Large checks use
finite differences of literal small layouts with the same dimensions.
