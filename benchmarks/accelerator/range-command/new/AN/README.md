# Sizing an archive of cumulative daily reports

A reporting service publishes comparison packs every two days. At close
m it has 2m days of history. Each pack compares two adjacent periods.
The second ends at that close. Both lengths can independently range
from one to m days. The archive stores every ordered pair separately.

Each pack contains a cumulative report for every day starting with its
first day. A report has a fixed header and one fixed-width entry per
day so far. Both sizes are in bytes. A pack spanning d days therefore
contains d headers and d(d + 1)/2 entries.

Summing over both lengths gives m²(m + 1) headers and
m²(m + 1)(7m + 11)/12 entries at close m. Summing these polynomials
through close n gives the factored integer formula in the specialist.
It handles up to 10¹² closes without enumerating packs. The byte count
excludes compression, file system overhead and sharing between packs.
