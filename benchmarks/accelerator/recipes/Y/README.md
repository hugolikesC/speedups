# Rehearsal bookings after scene edits

A theatre is comparing bookings for the same production. Each proposal gives a time limit in seconds and the rehearsal blocks in priority order. Start with a clear stage. Keep adding blocks until the next one would leave too little time to clear the stage. Return the number accepted and the seconds left after clearing, in proposal order, after every revision.

Each named block has a fixed opening set and a byte string with one byte per second of action. A means clear stage, B a table setting and C a staircase. The opening set uses the corresponding index 0, 1 or 2. Moving between sets costs extra seconds according to the directed table in the example. The crew goes straight from one block's closing set to the next preset. A block with no action still requires its preset.

The first frame shows the original schedule. Later frames give ordered edits with a block name, start, exclusive end and replacement bytes. Offsets refer to the latest action string for that block. The local stream retimes short passages in three blocks. The turnover stream rewrites three whole blocks per revision.

## How the operations fit together

Each scanner starts at the preset and remembers the last set. It charges one second plus the scene change on each byte. Deleting C from BCB removes both a 75-second change and an 85-second change as well as one action second. A scan can reuse unchanged passages once their entry state agrees again.

The watch receives each revised block's preset, closing set and elapsed time. A proposal depends on the blocks it accepts and the first one it rejects. Later blocks can change without affecting it. Shortening the rejected block can bring new dependencies into the next calculation.

The direct implementation recounts just the edited blocks. It prefixes the preset and counts the six possible pairs of distinct letters with bytes.count. Two copies of one such pair cannot overlap. It then checks all proposals again. These counts run in native code, and evaluating a short proposal is cheap. Building a scanner per block, tracking reads and updating many proposals after a rewrite can cost more than recalculating them.
