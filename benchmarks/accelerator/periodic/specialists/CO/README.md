# Summing subtitle timing error without replay

The state holds a frame index, display refresh count, subtitle timestamp and cumulative error. Each frame adds its display time minus its subtitle timestamp to the error. Both times use a 90,000 Hz clock. The rates stay fixed while the number of refreshes per frame follows a repeating cadence.

Write n frames as q cycles of length p and r remaining frames. One pass records the total H of the refresh holds and the sum of refresh counts before each hold, starting from zero. Save both quantities at prefix length r. Sum q copies and the prefix. Cycle k starts kH refreshes later than cycle zero, adding Hpq(q−1)/2 across complete cycles and Hqr across the prefix. Include the initial count n times and multiply by ticks per refresh.

Subtract the supplied subtitle once. Subsequent timestamps form an arithmetic progression from the first update, even for inconsistent starting fields. Zero frames preserve every field.

This takes O(p) integer operations and constant auxiliary space. Changes to frame rate or subtitle delay would invalidate the progression.
