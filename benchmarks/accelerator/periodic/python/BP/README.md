# Skipping unchanged fields in repeated schedules

The solver runs fewer than three periods directly. Otherwise it composes one period in schedule order. Sparse rows store nonzero coefficients and use a final coordinate fixed at one for offsets. Each step reads the previous rows simultaneously. Identity updates keep their rows, and copies reuse the source.

If a period maps x to Ax + b, consecutive state increments satisfy v_next = Av. The first increment includes every starting value. Fields unchanged over the full period have permanently zero increments, so their rows and columns can then be dropped.

Every finite difference of the increments follows the same linear rule. A repeated first difference guarantees repeating blocks of increments with a fixed drift. A zero higher difference stays zero, allowing exact summation with binomial coefficients. If neither shortcut applies, binary powering sums the increments. A partial period runs last.

With dimension d, period length p and n periods, worst-case arithmetic costs O((p + log(n + 1))d³) with O(d² + p) extra storage. Sparse rows can become dense, and wide integers cost more.
