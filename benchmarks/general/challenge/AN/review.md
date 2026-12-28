# Shift-invariant reuse with wide digits

The competitor caches exact rows and groups new rows by their signed
differences from the first byte. It inserts zero bytes between samples,
reads one little-endian integer and subtracts the first byte times a
repeated unit. Two keys of the same width are equal only if every
difference agrees. At the first differing digit their difference would
be nonzero, at most 510 in magnitude, and divisible by 65,536. Using
radix 256 alone would allow a carry to conceal a mismatch.

A shared key preserves all room comparisons and every contrast residual.
The route solver stores the cost minus eleven times the anchor, since
every path has eleven cells. The contrast solver also works directly on
the widened integer. Adding 2,048 to each signed threshold residual puts
it between 996 and 3,036. Bit 11 then marks every passing interior cell
without interference between lanes. The schedule solver keeps a sorted
availability list and the route solver updates six local column costs.

**Transfer requires a proven shift law and enough shifted repeats.**
Clipping a pixel or applying an absolute deadline can break that law.
Unrelated schedules pay for extra copying, arithmetic and hashing with
no shared answers. Sorted list movement can also dominate for many
concurrent bookings. The submitted skip rule reduces discovery overhead
on misses but can miss later repeats. This challenger always checks and
drops its shape table on a width change. Its different solvers mean a
whole-job comparison cannot isolate the cost of key construction.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
