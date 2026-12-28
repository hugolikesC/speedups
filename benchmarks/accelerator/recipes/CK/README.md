# Assigning relief staff in a public library

A shift supervisor reviews shelf labels, hold requests and room bookings
across eight service areas. Each report lists up to four queues that need
extra staff. A row gives the area number, service and number of additional
15-minute blocks. Queues with no shortage are omitted.

## Input and staffing rule

Each frame contains a complete ticket register and a roster of 24 pairs.
One byte represents one ticket. A dot marks settled work. Letters A, B
and C denote shelf labels, holds and room setups in area 1. The next three
letters cover area 2, continuing through X in area 8. Lowercase marks work
due by the next checkpoint. Uppercase work is due by the end of the shift.
Roster pairs give available staff minutes by the checkpoint and by shift
end in that same queue order. Both figures are cumulative, nonnegative
integers and the second is at least the first.

The library handles the two deadline groups separately. Each label takes
one minute to attach plus three minutes per started sheet of 12. Each hold
takes two minutes plus four per started cart of six. Each room setup takes
ten minutes. These are illustrative planning assumptions.

For each queue, take the larger of the two cumulative shortfalls, with
zero as the minimum. This assumes relief supplied early also counts
toward the shift total. Round the shortage up to 15-minute blocks **before**
ranking. Equal block counts favor the lower area number and then labels,
holds and rooms in that order.

For example, 13 urgent labels need 19 minutes. With no checkpoint cover,
the queue needs two relief blocks even if the shift total covers all work.

## How the operations fit together

The document scan counts the 48 active ticket codes. Adding counts works
at every byte boundary. The next stage converts the merged counts to
staff minutes. Rounding sheets or carts before merging would overcount a
batch split between fragments.

The watched ranking receives each queue's derived demand and current
roster as separate fields. It reads the roster only when work exists.
Unchanged queues can retain their shortage calculations. A final
transformation rounds minutes to blocks and the ranking selects positions.
The report recovers block counts for those positions and filters zeros.

Local reports follow one shift as batches arrive, settle or become urgent
and staff assignments change. Turnover reports compare separate shifts
with fresh registers and rosters. The ordinary Python path counts the
complete register and sorts the 24 scores on each frame. Finding reusable
document fragments and tracking dependencies can cost more than a fresh
calculation, especially when most queues change together.
