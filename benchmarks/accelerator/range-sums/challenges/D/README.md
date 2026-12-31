# When empty ranges reopen

An empty first branch can hide later contributions. The first three cases
have no leaves. One stops at the root, one has an empty second loop after a
huge outer range, and one pins a variable to zero. In that last case a
positive coefficient still gives an empty third range.

Three descending chains test the transition from no leaves to one and then
to a large weighted sum. A final pair restarts an empty range under every
parent and tests a stop that vanishes only when both inputs are zero.
The latter sum cancels two large quadratic contributions.

Run `python3 -IBS -bb check.py`. It validates the schema and directly runs
small loops. For each large case it varies the large constant and reconstructs
the answer by finite differences. Each affine summation increases polynomial
degree by at most one. Two extra samples check this bound.
