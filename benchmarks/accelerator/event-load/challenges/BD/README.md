# Uneven gaps between signed load changes

Each interval includes its start and excludes its end. The `stagger` case combines idle gaps with overlapping positive and negative loads. In `turn`, adjacent intervals exchange the same load at tick 14. Both have hand-written tick traces.

In `edges`, two isolated ticks retain the full negative load. Each nonzero level in `pulses` recurs at eight times its previous width, giving a geometric sum. In `nested`, square start times and cubic distances from the end produce unequal gaps. Successive loads alternate between positive and negative squares. The `rollover` case crosses both signed 32-bit limits in one change. Cancellations leave zero load throughout `erase` and single-tick peaks in `comb`.

The checker independently sums all events covering each gap between boundaries. It verifies sorted levels, elapsed time and the signed load integral with exact integers.
