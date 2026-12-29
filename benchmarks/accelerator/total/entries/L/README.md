# Probe for repeated keys at each stage

Each key stream has one exact type from int, str and bytes. Both functions must be pure, total and independent of identity.

A verified constant stream needs one answer. Other batches below 64 rows run directly. With at least 64 keys, sample the first eight and stride through the rest by the integer square root of the length. Three duplicate hits trigger a check for two more hits in adjacent positions. This can filter a single recurring field.

Repeated raw samples enable ordered dictionary grouping. Repetition after preparation selects a local `functools.cache`. Lookup restores original positions. Expected work and auxiliary space are linear.

Distinct records sharing expensive categories can benefit. For integers 0 through 4,095 reduced modulo 191, the sample misses every repetition and all 4,096 final calls run.

Run `python3 -B -S check.py`.
