# Kiln demand on rounded quarter hours

One firing nests its heater intervals inside fan operation. Subtracting consecutive widths gives the duration at each increasing power, even when rounding collapses an interval or the export ends early.

For n records the nominal grid has Q = 96 × ceil(n/24) quarters. Up to Q ticks a dense difference array suffices. Longer clocks preserve the nominal day count. Equal quarter widths let us count quarters and scale durations.

Otherwise distinct rounded boundaries are separated by at least floor(horizon/Q) ticks. Choose the largest power of two within that gap. Shifting timestamps into buckets of this width preserves order without collisions between distinct times. There are at most 2Q buckets. Store actual timestamps and charge the preceding load before applying simultaneous changes.

Storage is linear. Expected work is linear plus sorting the observed power levels. The shortcuts assume the workshop’s grid and positive single-firing meter order.
