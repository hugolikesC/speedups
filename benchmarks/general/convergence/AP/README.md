# Shared printer credit packs

A group of printers draws from one account. Each pack covers 100 credits.
A monochrome side costs one credit and a color side costs five. When a
pack runs out, the account automatically opens another and carries any
excess charge into it. A duplex sheet produces two side events.

The state is the number of credits consumed in the current pack, from
0 through 99. Event 0 records a monochrome side and event 1 a color side.
Each independent export supplies its opening state and a chronological
byte string of sides. Return the closing states in export order.

For example, starting at 97, a color side consumes the three remaining
credits and two from the next pack. One monochrome side then brings the
counter to 3. Starting at 98 with the same two events gives 4. Each event
adds a fixed amount modulo 100, which permutes the states. Every sequence
therefore preserves all 100 distinct starting positions. Reaching zero at
a pack boundary does not reset different accounts to a common state.

## Workload and control

Each seed produces 24 exports. An export closes at the first complete job
after reaching a target of 1,500 to 3,300 sides. Most jobs have one to
eight sides, with occasional runs of nine to forty. Accounts vary in their
mix of color jobs. Some monochrome jobs include a color cover.

The manual implementation reads the pack size and the two charges from
the transition table. It charges the monochrome rate for every side,
adds a surcharge for each color side counted by the built-in bytes method,
then takes the remainder once. It uses constant working space beyond the
answers and scans the event bytes once per history.

This calculation assumes fixed rates, immediate renewal and no other
events. It returns only the current pack position. It cannot report total
packs purchased or the points at which renewals occurred. Charges that
depend on the remaining quota would require a different calculation.

Run `python3 -B check.py` in this directory on Python 3.10 or newer.
The checks compare with chronological replay for both seeds, every binary
sequence through length six from every state, empty inputs and long runs.
