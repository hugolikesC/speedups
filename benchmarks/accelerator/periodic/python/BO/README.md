# Jumping by repeated changes

One complete schedule maps a state to Ax + b. Subtracting adjacent states
cancels b, so A advances each increment and every higher difference.
Equal increment vectors certify repetition from their first occurrence.
Each cycle adds the same displacement. If second
differences repeat, cycle displacements form an arithmetic progression.
A zero higher difference stays zero, permitting exact binomial extrapolation.

In d dimensions the first d + 1 increments are linearly dependent.
If necessary, fraction-free elimination finds the earliest dependence.
Its monic polynomial divides the monic integer characteristic polynomial of A,
so its coefficients are integers. Substituting consecutive states for
increments gives a state recurrence. Each binary digit doubles a shift
and optionally advances once. The recurrence reduces the resulting weights
to the sampled states.

Short runs and partial periods execute directly. Scalars use geometric sums.
For p steps per period and n complete periods, worst-case work takes
O(p d³ + d² log(n + 1)) integer operations. Elimination can produce large
intermediate integers. Long cycles increase sampling costs.
