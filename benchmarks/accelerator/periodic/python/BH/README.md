# Doubling changes over repeated schedules

Run short schedules directly and handle one field with a geometric sum. For longer runs, split ticks into complete periods and a final prefix. Two ordinary periods give the first two changes in state. Offsets cancel between successive states, so the linear part A of a period sends each change v to the next change Av.

Two periods advance the state by v + Av. If the remaining period count is odd, take one period first. The paired change then becomes A applied to v + Av. Square A, halve the remaining count and repeat. Apply the final prefix in its original order.

The solver also checks successive differences. Each new difference applies A minus the identity to the previous one. Once zero appears, the binomial formula is exact. Quadratic and cubic cases can finish before matrix construction.

Sparse rows skip zeros and reuse unit selections. Squaring can make rows dense, costing cubic work in the dimension per doubling. Integer costs grow with bit length.
