# Boarding cable cars without splitting parties

A station planner replays a repeating line of parties of one to four
people. Each state identifies a service pattern, the next cabin in its
rotation and the first waiting party. One step fills the cabin in order.
If the next party cannot fit, it waits for the following cabin. Different
starting positions can therefore lead to the same queue.

Cabins normally offer six, eight or ten seats. In mixed rotations a bike
rack takes two places in one cabin. Short patterns use a uniform fleet.
The signed departure cost counts passengers above or below a target of
one fewer than the normal seat count. A replay reports the final state
and cumulative difference in passengers.

Some forecasts begin at opening and others resume during service. The
synthetic queue never runs dry. The model excludes arrival times,
passengers leaving and changes to boarding rules.
