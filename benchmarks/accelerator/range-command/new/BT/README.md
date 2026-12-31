# Archiving early inspections and late rechecks

An early shift inspects between one and n parcels. The late shift can recheck each parcel once. A capacity study includes one batch for every possible pair of counts, including days without rechecks.

At closing, the writer indexes the originals, links each recheck to its original and then saves all records serially. Each operation has a fixed duration in microseconds. The result sums the time from closing to each completed write across the study. It measures cumulative record latency. With no batches the result is zero.

Each record incurs the full setup delay. With r records, the write delays add up to r(r + 1)/2 times the duration of one write. Summing over rechecks and then originals gives a fourth-degree polynomial. The shortcut uses a fixed number of integer operations. The model excludes retries, parallel writes and variation in record size.
