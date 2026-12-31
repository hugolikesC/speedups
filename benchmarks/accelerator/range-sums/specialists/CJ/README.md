# Total distance gaps in a bicycle gearing table

The generator uses the same count n for front chainrings and cadence samples. Every cadence compares each pair of rings once. The distance gap in millimetres equals the wheel rollout multiplied by the cadence, the tooth spacing and the difference in ring indices. The specialist reads the three scale parameters and starting cadence from the expression.

The cadences form an arithmetic progression. Their sum is n times the sum of the first and last values divided by two. For larger ring j, the gaps to smaller rings run from one through j. Adding those triangular numbers gives n(n² − 1) divided by six.

Multiplying the two sums allows one exact division by twelve. Fewer than two rings give zero. The formula uses a fixed number of integer operations, though operand sizes grow with n. The checks use direct comparisons, finite differences and independent concatenation of ring blocks.
