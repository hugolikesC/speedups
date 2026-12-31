# Playback time for every cue window

A recording of n equal blocks has n + 1 boundaries. Choosing two distinct boundaries specifies a nonempty window, so the queue pays for n(n + 1)/2 silent lead-ins.

To count playback, mark one block inside a window. Its start boundary, the marked block's left boundary and its end boundary have indices a ≤ b < c. Replacing c with c + 1 and b with b + 1 gives three strictly increasing indices drawn from 0 through n + 1. This reversible mapping counts n(n + 1)(n + 2)/6 block plays, including repeats.

The specialist reads the block count, spacing and lead-in from the supplied inputs. It combines both counts before one exact division. The number of arithmetic operations stays fixed even for an empty queue. Integer sizes grow with n.

This calculation assumes the supplied inclusive windows and uniform timing. Checks compare direct runs with the formula and validate large totals by finite differences and repeated concatenation.
