# Jumping through repeated affine schedules

Short runs apply each simultaneous update directly. For long runs, a complete reset in the final full period erases all earlier work. Otherwise, compose a period in execution order. Sparse rows combine only the outputs they read. Dense rows use dot products. Apply the remaining partial period last.

When each output reads at most one input, squaring needs just a source index, multiplier and offset per field. Independent scalar updates use a geometric sum.

For coupled updates, write the period as F(x) = Ax + b. Each successive forward difference is the previous difference multiplied by A minus the identity. Once a whole difference vector vanishes, every higher difference vanishes too. Newton’s binomial formula then gives the exact state. If the check fails, square the period map and apply each selected binary power directly to the state vector.

For dimension d, period length p and q complete periods, dense work takes O((p + log(q + 1)) d³) integer operations and O(d²) extra space. Failed probes and large integers add cost.
