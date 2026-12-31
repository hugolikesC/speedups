# Nested reservations and simultaneous changes

Each reservation applies from its start through the tick before its end. In a nested stack, the active load at each depth is the sum of the weights down to that depth. Subtracting consecutive window lengths gives the duration. The deepest window contributes its entire length.

One stack exceeds four billion units. Another alternates charges and credits across a quadrillion ticks. Duplicate reservations with a partial correction leave one unit per layer. Two separated stacks revisit the same levels. Signed odd weights sharing one start give alternating positive and negative totals.

The checks combine changes at distinct endpoints and count each intervening gap once. They also verify the signed integral, trace two short examples by hand and require an empty result for zero elapsed time.
