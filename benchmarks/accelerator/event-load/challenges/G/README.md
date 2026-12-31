# Signed loads near the final tick

All eight cases leave a long idle prefix. Moving a short pattern to the right adds that prefix to the duration at zero. Stretching the pattern multiplies its internal durations, including any cancellation time. The last tick counts, while a zero-length event at the horizon contributes nothing.

Two handoffs test simultaneous starts and stops. Separated intervals return to the same level across a gap. Nested intervals spend two ticks at each depth except the single deepest tick. Repeated opposing batches cross both signed and unsigned 32-bit magnitude limits on adjacent ticks.

The checks independently evaluate one point between each pair of distinct boundaries, weight it by the interval length and verify the signed integral. Three short endings also have explicit tick sequences. No check scans the long idle prefix.
