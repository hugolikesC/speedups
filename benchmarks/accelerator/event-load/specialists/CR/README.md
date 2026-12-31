# Time at each laundry load

Each booking contributes watts at its start and removes them at its end.
For sparse bookings we sort a dictionary of changes. Once there is at
least one booking per eight array positions, we use an array. This cutoff
is a heuristic.

The export rounds boundaries from a week of 2,016 slots. On fine grids,
adjacent boundaries differ by at least the horizon divided by 2,016 and
rounded down. We choose the largest power of two within that gap. Shifting
by its exponent puts distinct boundaries in distinct ordered cells. We
keep the original ticks to measure durations. Coarse grids use tick indices
directly. Either array has at most 4,032 cells.

The sweep credits each span to the previous load before applying simultaneous
changes. It includes idle time at both ends. Arbitrary timestamps outside
the weekly export could collide in a shifted cell.
