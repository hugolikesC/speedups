# Fees for wagons waiting in a rail yard

A freight operator needs the total bill in cents for a block of wagons occupying a siding for n hours. Hour x counts from zero. A crew fee applies once per block in each of the first and last hours. A one-hour stay incurs one crew fee.

Storage starts after a grace period of four to sixteen hours. The hourly rate per wagon rises by a fixed increment until it reaches a ceiling. A congestion supplement applies during paid hours strictly inside a forecast window. At either boundary the quadratic forecast equals zero and the supplement disappears.

The synthetic tariff varies by seed and assumes the same wagons remain throughout. Large horizons test integer arithmetic. The check sums rising prices as an arithmetic progression and counts congestion hours by intersecting intervals. Only short stays use the literal hourly loop.
