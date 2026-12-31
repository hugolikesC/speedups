# Dense updates with slow growth

Every supplied coefficient, offset and starting value is nonzero. Signed products can still cancel exactly. Two updates share a linear part. One restores the state after two ticks while the other adds a fixed displacement. Checking only matrix powers would miss that drift.

Other cases hide a reset, a projection, rotations and a chain of partial sums. The chain exceeds 64 bits despite polynomial growth. Two schedules stop inside a period. Reversing their phases changes the answer.

The checks verify each growth law on zero and unit vectors and compare literal runs with independent answers.
