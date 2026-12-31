# Jumping through repeated affine schedules

`advance` runs short schedules directly. For longer runs, write one period as P(x) = Ax + b. The first forward difference is P(x) − x. Applying A to any difference and subtracting that difference gives the next order.

The solver checks up to three orders. If A maps a difference to exactly r times itself, all higher differences follow a geometric progression with ratio r − 1. The binomial theorem sums their contributions for any number of periods using integer arithmetic.

Otherwise the solver composes sparse rows in schedule order and squares whole periods. Reset rows discard prior inputs. Copy rows reuse an existing row. If every row reads at most one field, each dependency path ends in a reset or a scalar cycle. If squaring preserves the linear part, all increments after the first are equal. Any partial period runs last.

For dimension d, period length p and q periods, dense fallback costs O((p + log q)d³) arithmetic operations and O(d²) extra space. Squaring can fill sparse rows. Large integers increase operation costs.
