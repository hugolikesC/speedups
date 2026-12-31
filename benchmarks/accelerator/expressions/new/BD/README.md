# Bookbinding capacity by print run

A print broker screens binding jobs for overtime risk across a network of production lines. Each run references an edition. Its spine thickness includes the paper in each folded section and a cover allowance. A line can bind the edition when its maximum thickness reaches that spine width. Each opening on a compatible line counts separately, even when two shifts have identical hours.

For every pairing, deduct planned stoppages, cleanup, tooling and edition preparation from the available minutes. Convert the balance to tenths of a second. Each requested copy and each spoilage allowance copy consumes a machine cycle plus an edition-specific delay.

The report lists each run's compatible opening count and total signed time remaining. Dividing by the count gives mean slack across those alternatives. A deficit represents overtime. Runs with no compatible opening are absent. This screening model neither assigns bookings nor estimates competition between runs.
