# Home meter interval charges

A home energy report shows the charge for each meter interval in cents.
The synthetic meter records total watt-hours over an interval. Since it
does not report the load within that interval, the display allocates the
energy evenly over its quarter-hours. Each channel is priced separately.
The whole-house reading already includes the measured circuits.

The low 20 bits of a reading hold unsigned watt-hours. The next six hold
the number of quarter-hours minus one, giving lengths from 1 to 64.
The remaining high bits are the signed starting quarter-hour relative
to a Monday at midnight. The clock uses fixed 24-hour days. There are
no mutable fields. A frame returns all charges in reading order, including
duplicates.

## Pricing rule

Rates are synthetic millionths of a credit per watt-hour. Intervals include
the start and exclude the end. Times outside these bands cost 120.

| Days | From | Until | Rate |
| --- | --- | --- | ---: |
| Monday through Friday | 07:00 | 10:00 | 260 |
| Monday through Friday | 10:00 | 17:15 | 180 |
| Monday through Friday | 17:15 | 20:45 | 390 |
| Monday through Friday | 20:45 | 23:00 | 210 |
| Saturday and Sunday | 08:00 | 21:00 | 183 |

The first stage multiplies watt-hours by the mean interval rate and
rounds to whole microcredits. The second rounds to cents at 10,000
microcredits per cent. Both round ties upward. A Saturday reading of
33 Wh from 07:45 to 08:15 spans rates 120 and 183. Its charge goes from
4,999.5 microcredits to 5,000 and then to one cent. Rounding directly
to cents would give zero.

## Traffic and shared work

Ordinary reports cover 35 days of half-hour readings from the main
meter, heating and outlets. The timestamp and energy make most readings
distinct. Their 5,040 interval calculations use just 336 combinations
of weekly start and duration. The archive instead has 32 weekly reports
from two independently sampled circuits. Batching and occasional delayed
readings vary both the start and duration. A single interval can span
several rate bands.

The specialist builds a cumulative rate table for one week plus the
first 63 slots of the next. A week has 672 slots. Even a maximum-length
interval beginning at slot 671 ends within that extension. Subtracting
the cumulative totals at its endpoints gives the exact rate sum S.
This shares work between intervals of different lengths as well as
between repeated requests.

For duration d and energy E, the specialist computes
`(E*S + d//2 + 5000*d) // (10000*d)`. Adding 5,000 to the rounded
microcredit charge is equivalent to adding 5,000 times d to the numerator
before dividing by d. The discarded fraction of a microcredit cannot
change the final integer division by 10,000. The specialist prepares
the two constants for each duration inside the call.

A general runtime could apply this transformation to an exact sum over
a known periodic table. It needs the period, a bound on interval length
and the integer rounding rules. Repeated examples alone cannot establish
those properties. Building the table costs work on every job. Changing
prices or irregular clock days would require a different calendar model.

Run `check.py` without arguments to compare the specialist with fresh
two-stage results and an independent per-quarter calculation. Checks
include signed timestamps, all weekly starting slots, all durations,
duplicate readings and retained replies.
