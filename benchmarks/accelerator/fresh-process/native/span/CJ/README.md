# A compact segment tree for minimum, maximum and sum

Each leaf summarizes two adjacent values. The tree keeps individual values in the input and stores at most one summary per input value, including the unused slot at index zero. Construction combines children from the bottom up without padding to a power of two.

A query first takes any unpaired values at the edges of its half-open window. This also handles an odd final value. Each step then takes exposed boundary nodes and replaces the remaining sibling pairs with their parents. Every requested value contributes exactly once. Minimum, maximum and addition are associative and commutative, so one accumulator suffices. An empty window returns the largest signed 32-bit integer, the smallest, and zero.

The largest possible sum magnitude is 2^48, within signed 64-bit range. Construction takes linear time and space. Queries take logarithmic time. For a few short windows, direct scans can avoid most of the setup.
