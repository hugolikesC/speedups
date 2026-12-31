# Negative rebate streaks

A negative load credits an account each tick. Each rebate includes its start and excludes its end. Touching rebates can sustain one uninterrupted credit. An offset can cancel that credit for part of its run. Idle and fully cancelled ticks share the zero bucket.

The pulse pattern spends two ticks at each of three negative levels and one at zero. Nested credits of sizes one through k give the negative triangular number at depth k. Every depth lasts two ticks including the idle margins.

Three long timelines test one-tick adjustments, widely spaced boundaries and stacked rebates around the signed 32-bit minimum. The check recomputes each span from its covering events, verifies the total signed amount and compares two short histories against hand-written tick sequences.
