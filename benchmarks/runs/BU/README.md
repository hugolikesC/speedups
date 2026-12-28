# Elevator movements and stops

`cases(seed)["elevator-stops"]` returns a specification and 80 independent
requests. The model uses 20–32 floors, arbitrary integer costs and abstract
ticks. It describes no physical timing or safety behavior.

A state is `3 * floor + mode` with floors numbered from zero. Modes and
events share the codes `STOP = 0`, `UP = 1` and `DOWN = 2`. A request
`(start, runs)` begins with zero cost. Each `(event, count)` in the tuple
of runs repeats the event 0 through `2**63 - 1` times. For each tick in
state `s`, add `costs[s][event]` and enter `nexts[s][event]`, where
`spec = (nexts, costs)`. Empty runs and zero counts have no effect.
`special(spec).apply(request)` returns `(final_state, total_cost)`.

- A movement advances one floor and sets the direction. The edge charge
  is positive going up and negative going down. Add the launch fee from
  rest or the reversal fee when switching direction.
- A stop pays the floor's idle rate plus its braking fee if moving, then
  sets the mode to rest. Reaching an endpoint exactly retains motion.
  Each further outward tick acts as a stop.

For example, the three-floor fixture in `check.py` starts at rest on
floor 0 in state 0. Two up ticks cost `4 + 7 + 10 = 21`. Reversing costs
`9 - 8 = 1`, so `(0, ((UP, 2), (DOWN, 1)))` returns `(5, 22)`. A third
up tick before reversing would stop at the top, changing the result to
`(5, 27)`.

The specialist scans inward from each endpoint. It records each state's
distance and cost to reach that endpoint, sharing one landing table per
direction. After the first moving tick the original mode no longer
matters. Subtracting the landing's remaining cost gives the exact charge
for a shorter run. Any positive stop interval costs one applicable braking
fee plus the idle rate times its length.

This relies on the generated state layout and transition rules. With
`S` states and `R` runs, setup takes O(S) time and space. Each request
takes O(R) arithmetic operations and O(1) extra integers. Integer storage
and arithmetic depend on the bit length of the total. No history is kept.

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
