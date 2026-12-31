# Reading a bounded affine schedule

The reader collects up to 16 state values locally. For dimension d, a valid matrix contributes exactly d + 1 opening brackets. Counting those bytes in the remaining input gives the schedule length. When only one matrix could fit, the reader skips that pass. It checks the minimum encoding length and the 16-matrix limit before allocating.

One integer buffer holds the state and every matrix row, at most 4,368 numbers. Each slice ends at its own capacity so appending cannot overwrite a neighbour. Up to two rows fit in a single object with their slice descriptors. Larger schedules use separate descriptor arrays.

Every number, separator and bracket is checked. Zero ends a number even after a minus sign. Each accepted magnitude stays small enough for one more decimal step without overflow. The reader accepts only this integer format and rejects inputs over 128 KiB.
