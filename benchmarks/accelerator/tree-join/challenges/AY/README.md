# Signed endpoints in tree joins

Both signed 32-bit limits are valid keys and group labels. Reserving either for a missing entry can drop a match. Ignoring the sign bit merges the minimum with zero and the maximum with minus one. Sorting labels as unsigned integers also changes their order.

One case places the nearest integers in the selected child column and the exact endpoints elsewhere. It has no matches. Other cases pair different keys within a group, preserve duplicate choices through cancellation and distinguish equal magnitudes with opposite signs. A twelve-table chain switches endpoints at every step. Only two complete paths survive.
