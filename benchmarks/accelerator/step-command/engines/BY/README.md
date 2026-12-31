# Skipping whole periods by checking displacement

Short runs read each step into a separate vector so every row sees the old state. For long runs the engine first tries six periods. Let F be one period with linear part A. If two boundary states differ by D and their successors also differ by D, then AD equals D. Every subsequent pair at that separation has the same displacement. A saved boundary state plus a whole multiple of D gives the requested period boundary, even after an initial reset.

For longer runs without a match the engine composes steps in order and applies binary powers to a copy. If powering overflows, the original trajectory can still reveal displacements up to sixteen periods apart. Both paths finish with the literal partial period.

Bounds on operands permit unchecked inner loops when every partial sum fits. Other operations check signed limits before multiplication, addition or subtraction. Excessive growth can force a decline even for a small final answer.

With d fields, p steps per period and q periods, powering costs O((p + log q)d³) work and O(d²) storage.
