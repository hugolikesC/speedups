# Replaying café counters by consecutive stages

A regular schedule occupies consecutive stage numbers and jumps back to its start. Each optional group runs once and jumps directly into that schedule. A backward pass records each run’s exclusive end and the signed cost of finishing it from every stage.

Before the first jump, subtract two suffix costs. Otherwise, charge the first suffix. Add the entry offset to the remaining steps and divide by the cycle length. The quotient counts turns and the remainder gives the final offset. Charge whole turns plus the entry suffix minus the final suffix. Check the product for overflow before using machine arithmetic.

A counter holds at most 67 tickets of six stages each. Sparse batches index 803-stage windows covering 401 neighbors on either side when that costs at most one full scan. Larger batches share a single index. Work and storage are linear in stages plus requests.
