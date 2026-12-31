# Clearing counters without losing their last contribution

Let M be one million and t the number of completed steps. Every row reads the same incoming state.

- **handoff** clears 37 while two other fields still use it. They receive 2 × 37 − 11 and −8 − 3 × 37. The last total becomes 12 + 5.
- **expiredscale** drops −M⁴ on step four. The surviving ledger collects −13 and M², starting at 29 and paying 3 each step.
- **deposit** consumes two fields to add 372M² + 36854M. Including the initial 775807 and 9223t gives the largest signed 64-bit integer.
- **alternatingdebit** deducts 20000 from each balance every two steps. The last swap and unequal deductions leave the signed minimum and its successor.
- **cascade** consumes −11 once. Repeated summation gives −11 times the binomial coefficient choosing i − 1 from t − 1 at zero-based field i above zero.
- **closingbatch** deducts fifteen times each successive rate before clearing the batch. Rates start at 5 and rise by 3. The last fifteen steps leave the latest batch unpaid.
- **counterbalance** swaps 10 and 8, alternating the third field between ±M. Changes of −M² and M² cancel in pairs. The fifth field clears immediately.
- **reopened** clears every field after six steps. Four remaining steps load 999983 and shift it three times, giving −999983M³.

The highest polynomial degree is fourteen. The checker independently composes homogeneous matrices, bounds products and partial sums to 4096 bits, and compares short prefixes with literal updates.
