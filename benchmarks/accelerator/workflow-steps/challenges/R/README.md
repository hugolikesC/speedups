# Walks across prime-length cycles

These eight batches contain nine cycles with prime lengths from 2,039 to 5,987. A step charges the state being left. A 3,961-step approach tests this distinction at a deposit gate. Arriving at the gate leaves the deposit unpaid. The next step charges it and completing the lap returns it.

Other examples interleave disconnected rounds, reverse a route and enter a cycle at two different positions. Large signed charges can cancel to one unit per lap or produce totals beyond signed 64-bit range. One batch needs only seventeen individual steps across seven requests, so building an index for the entire route may cost more than walking.

Expected totals use wrap counts, differences of endpoint values and short sums. Run `python3 -IBS -bb check.py` to verify every ordered reply by doubling transitions and their charges, independently of the cycle formulas.
