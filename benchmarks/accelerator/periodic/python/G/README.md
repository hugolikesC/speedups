# Jumping through repeated affine updates

Split the ticks into complete periods and a final prefix. Short runs and the prefix use simultaneous row updates. Small dense loops unpack the previous state once. A single field admits a geometric sum.

For longer runs, inspect up to d + 1 periods in dimension d. If a period maps x to Ax + b, its successive changes evolve by A alone. Equal changes therefore start identical sequences of future changes. Jump over complete repeats by adding their displacement, even if the state itself never repeats.

Higher differences also evolve by A. Once one vanishes, it stays zero. Repeated summation gives the state r periods ahead by weighting each latest backward difference of order k by the binomial coefficient C(r + k − 1, k).

If neither shortcut applies, finish small remainders directly or compose the period in order and square it for binary powering. With p steps per period and q periods, worst case arithmetic work is O((p + log(q + 1))d³) with O(d²) extra space. Unsuccessful probes add work, and wide integers cost more.
