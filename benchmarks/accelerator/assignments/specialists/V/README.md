# Counting pairs of newspaper editions

Every two runs print both orders once and restore their original order. Multiply the sum of their bundle counts by the number of complete pairs. Do the same for rejects. If one run remains, include the first order once more and swap the two orders.

Each bundle contributes 25 copies to both counters. Only the press counter includes rejects. Both counters retain their starting balances. After any positive number of runs the second order is the one just printed, so its gross copy count gives the last run. With zero runs the original last run must survive, even if unrelated to either order.

The shortcut assumes fixed alternating orders and a constant bundle size. It uses a fixed number of integer operations and temporary values. The bit length of the totals grows at most logarithmically with the run count.

The checks compare short runs directly. For long runs they compose a linear map obtained from single runs on unit vectors.
