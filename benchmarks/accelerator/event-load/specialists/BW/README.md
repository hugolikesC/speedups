# Indexing seat changes by timetable resolution

The bus timetable rounds integer seconds from a 57,600-second service day to reporting ticks. If the horizon is at least that long, two different seconds stay at least the integer quotient of horizon by 57,600 ticks apart. A power-of-two bucket no wider than this gap can hold only one distinct timestamp. A shift locates the bucket. Saving the original timestamp preserves exact durations despite rounding.

Shorter horizons use tick indices directly. When either index would exceed eight slots per record, the solver sorts only the distinct changed times from a dictionary.

Each boundary contributes its preceding duration before all seat changes take effect together. Amendments never exceed their original bookings, so a growing array indexed by nonnegative seat demand returns levels in order. The two array paths take linear time and space. The sparse path adds sorting and assumes ordinary dictionary costs.
