# A wagon bill without hourly iteration

The first and last occupied hours each incur a crew fee for the whole block. They coincide for a one-hour stay. Only hours after the free period incur per-wagon charges.

Start by billing each paid hour at the ceiling. Let u be the remaining gap below that ceiling and r the positive hourly increase. For F(u) = u(u+r), subtracting F(u−r) gives 2ru. Consecutive differences cancel, so two endpoint values recover the total discount. Stop at the first negative gap if reached. A zero gap contributes nothing.

Completing the square recovers the congestion radius by integer square root. Strict positivity covers twice the radius minus one hours. The generated center lies between 35 and 70 percent of the stay before rounding, and the interior extends at most 18 percent each way. Only the free period can truncate those hours. The calculation assumes these tariff rules and uses constant storage.
