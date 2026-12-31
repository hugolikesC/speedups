# Counting printed repeats from the final queues

Both layouts appear on every press sheet. Each run consumes its layout’s
pending repeats before adding new requests. After one sheet, both queues
depend only on arrivals since their respective last cutoffs.

Scan the last sheet in chronological order, starting at the next scheduled
run and wrapping once if necessary. For shorter jobs, scan only the visited
prefix. Clear the active queue and add both arrivals at each visit. In
parallel, count each position’s arrivals and alignment strip once per
complete sheet, plus one more for positions in the final prefix.

Opening stock plus arrivals minus final stock gives printed repeats.
Lane counts, pitches and gaps must stay fixed per layout. At most 319
small and 151 wide repeats arrive per tick. Through 10¹⁵ ticks, labels
and waste fit signed 64 bits. Feed is bounded by 85,963 millimetres plus
30,929 millimetres per tick. When that bound exceeds the signed limit,
the feed calculation uses arbitrary precision.

Work scales with sheet length and storage stays constant.
