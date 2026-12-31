# Jumping from changes in a repeated schedule

One period applies an affine map with linear part A. Run short requests directly. For longer ones, observe at most eight complete periods. Consecutive state differences evolve by A because the offsets cancel. Equal differences therefore predict the same future increments. Sum the repeated increments by whole cycles and a partial cycle. Higher differences also evolve by A. When two successive values agree, continue the lower orders exactly using binomial coefficients.

Otherwise let v be the next change and M the current block's linear part. Two blocks add v + Mv. Consume an odd block first, then double the block length and square M. If Mv equals v, all remaining changes are identical. Keep only columns reachable from nonzero changes, including dependencies that activate later. Replay any final partial period in order.

For dimension d and period length p, dense work costs O(d³(p + log ticks)) integer operations and O(d²) space. Dense mixing can defeat pruning. Integer costs increase with bit length.
