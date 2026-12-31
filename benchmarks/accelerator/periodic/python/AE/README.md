# Following changes through a repeating schedule

Evaluate one period and subtract the initial state. Offsets cancel when two states follow the same schedule, so each successive change follows one fixed linear map. Sparse changes traverse outgoing dependencies discovered on demand at each step. Broad changes use row products. Short runs can finish directly.

A repeated change gives a cycle whose total drift scales with the number of copies. Backward differences obey the same linear map. If one vanishes, it stays zero, and binomial coefficients sum the remaining changes exactly.

Once sampled changes outnumber the coordinates they have touched at period boundaries, integer elimination finds a linear dependence. Applying the map preserves this relation forever. Taking the difference between consecutive states gives the corresponding state recurrence. Binary squaring combines shifts using that recurrence. The final partial period runs in order.

For dimension d, period length p and n complete periods, the worst case uses O(p d³ + d² log(n + 1)) arithmetic operations and O(p d²) storage. Dense dependencies, large integers and elimination can make setup costly.
