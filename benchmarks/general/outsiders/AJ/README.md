# Routing parcels across two packing lines

This application uses the `screen` operation from trial AJ to allocate
individual parcels between two lines. A byte gives line B's intended share
in units of 1/255. Zero forces line A and 255 forces line B. Intermediate
values divide work between the lines according to their rated capacities.

The payload is `('screen', carry, quotas)`. The initial carry is an integer
from 0 through 254. After each parcel, add its quota to the carry. At 255
or above, send the parcel to B and subtract 255. Otherwise send it to A.
Return the final carry, the number sent to B and all assignments in arrival
order as bytes, with 0 for A and 255 for B.

For example, with carry zero and quotas 85, 255, 85, 0, 85, the assignments
are 0, 255, 0, 0, 255. The final carry is zero. Both mandatory assignments
leave the progress toward the next flexible B assignment intact.

## Two shifts

Each lot uses one of five equally likely carton classes. Two classes require
specific equipment, one on each line. Three can use either line. A pair of
integer capacities between 1 and 9 determines the flexible quota by rounding
255 times B's share of the combined capacity to the nearest integer, with
ties rounded up.

- The ordinary shift has 180 lots of 4 to 80 parcels and a single capacity
  ratio for all flexible work.
- The adverse shift has 1,500 custom lots of 1 to 9 parcels. Each flexible
  lot has its own capacity pair because the carton setup affects throughput.

Both shifts start with a sampled carry. The trial's tiled image repeats a
fixed pattern. Here, lots have irregular boundaries, and a common flexible
quota can persist across unrelated assignments. The model assumes both lines
can accept their assigned work and has no feedback from queue lengths.

## Specialist and limits

The specialist accepts any valid `screen` stream. It removes mandatory
positions temporarily. If the remaining quotas all equal a value q, carry
returns to its starting value after 255 divided by the greatest common
divisor of 255 and q steps. The specialist generates at most one period,
repeats it to the required length and places consecutive slices into the
flexible spans. Division of the total flexible quota plus the original
carry by 255 gives the flexible B count and final remainder.

A single different flexible quota triggers a direct pass after the initial
scan. Many isolated flexible parcels can make copying individual spans
expensive. The specialist takes linear time and linear temporary space,
including the filtered quotas and intermediate assignment bytes. It needs
the complete schedule before choosing a method.

Run `python3 -B check.py PATH_TO_TRIAL` with the path to AJ's Python file.
The checks compare all three trial methods and the specialist with an
independent cumulative quota calculation, including changes near the end
of a shift, empty streams and boundaries of short and long periods.
