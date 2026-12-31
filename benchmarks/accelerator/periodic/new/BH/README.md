# Winding spare spools for sewing machines

A workshop alternates between a shallow thread spool with three layers and a deeper spool with four. Each tick winds one layer. The state records feed motor pulses per spindle revolution, turns and pulses on the active spool, and cumulative turns and pulses on completed spools.

Each layer uses its programmed rotation count times the current feed setting. Outer layers take fewer turns to leave clearance at the edges. The controller increases feed per turn as the winding diameter grows. On the last layer it credits the entire spool, including that layer, to completed production and loads a fresh spool with starter wraps already in place.

The active fields reset at each changeover. Each complete pair adds fixed amounts to the production totals, giving linear growth. Pulse counts describe commanded motion. The model excludes slip, thread breaks and time spent changing spools.
