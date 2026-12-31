# Advancing counters by repeated differences

Split the requested ticks into whole periods and a final prefix. Run up
to nine periods directly, writing simultaneous updates into a separate
vector. For longer requests, look for equal changes between consecutive
period boundaries.

One period maps x to Ax + b. Each difference therefore maps to A times
that difference. If a difference repeats, every later difference repeats
at the same spacing. Multiply the displacement between matching positions
by the number of complete repetitions and add the saved state at the
remaining phase.

Without a usable repeat, compose the schedule in order, square the rows
in alternating buffers and apply powers selected by the period count.
Both paths finish with the original prefix. For p steps and d fields,
composition and powering cost O((p + log ticks)d³) work and O(d²) space.

Small inputs use a proven absolute bound. Other arithmetic checks signed
limits before each operation. An oversized intermediate can force a
decline even when later cancellation would make the answer fit.
