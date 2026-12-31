# Lighting durations by service day

Each bank starts its day with step strips and landing lamps. Even the last cleaning shift ends by slot 76 of 96. The solver groups entries by service day in dispatch order. Days are independent, so the calendar needs no global sort.

A bank contributes at most five entries. Among five or fewer, another bank must put an opening shift in the third or final position. Shared days combine changes at 77 local boundaries. For one bank, the solver counts cleaning and service durations directly. Weekday adjustments are disjoint. Weekend daylight and traffic can overlap, so their intersection receives both adjustments.

Clipping preserves these relationships. Subtracting all accounted durations from the horizon includes every idle gap. The solver assumes this roster order and timing. For n entries and k output levels, expected work is O(n + k log k) with linear storage.
