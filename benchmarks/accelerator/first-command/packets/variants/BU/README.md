# Town bus dispatch totals

A single route query sums slices of the approach and circuit, avoiding a
prefix table. Multiple queries share one table. Dispatch uses the supplied
schedule directly. One departure needs only a rotation and two additions.
For longer runs, count backwards from the last return. Each earlier copy
of a return adds a fixed number of later visits to its contribution,
so an arithmetic series replaces repeated rotations.

These shortcuts assume consecutive route stops, dense tariff codes and
the specified bus rotation. Slice copies and extra arithmetic may outweigh
the setup saved on short jobs.
