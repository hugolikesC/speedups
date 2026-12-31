# Checked affine schedules with short repeating changes

Each step reads one state and writes another. The engine handles short runs directly. For longer runs it observes up to four complete periods, checking for fixed states, returns to the start and repeating changes.

Let F advance one period. Suppose k periods move the starting state x by v. If the next period produces F(x) + v, the linear part of F fixes v. Every block of k periods therefore adds v, even after a partial block. The engine checks this for k from one through three.

Otherwise it composes the schedule in order, squares that map and applies powers selected by the remaining period count. A final schedule prefix handles leftover steps. For d fields, p steps per period and q periods, dense work is O((p + log(q + 1))d³) with O(d²) scratch space.

Signed bounds guard each operation. If matrix arithmetic fails, the engine retries the remaining complete periods directly only when they span at most 128 individual steps. Other overflows can require fallback even when the answer fits.
