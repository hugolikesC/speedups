# Planning an art trolley circuit

A studio trolley carries print trays to mounting, mounted work to packing and reusable trays back to printing. Each tick completes one leg. The first three fields give the current and upcoming tray counts. The next three give travel times in seconds in the same order. Both schedules rotate together after each delivery.

The studio counts tray transfers and elapsed seconds. Each leg adds ten seconds for parking and eight seconds per tray for loading and unloading combined. Returning empty still takes time. The initial counters include up to 24 completed circuits.

Each leg occurs once per three ticks, with any remainder assigned in order. The counters grow linearly. Through 10¹⁵ ticks the generated totals fit in 58 bits and the composed coefficients and offsets in 54 bits.

This capacity model assumes fixed loads, independent supplies at each station and no waiting for other staff.
