# Locker charges from the two demand cutoffs

The solver assumes the fixed locker tariff, with one or two free opening
slots and demand x(s−x) at slot x, where s equals n−1. It charges the
base rate in cents once per paid slot. Sessions shorter than three slots
have no interior demand.

Each supplement requires a minimum integer score T. The busy cutoff is
inclusive. For the strict peak comparison, raise the cutoff by one.
Both minimum scores are attainable when n is at least three, since both
percentages are below 100 and the maximum score is positive.

Completing the square gives (2x−s)² ≤ s²−4T. Let r be the integer square
root of the right side. The first eligible slot is floor((n−r)/2).
Reflection gives the exclusive end as n minus that first slot. Clipping
the start to the paid period accounts for waived supplements. Two integer
square roots suffice regardless of session length.
