# When the counter stops changing

A free step can still change the state. One path alternates between high
and low labels for 4,095 steps without changing the counter. Another takes
a deposit on the first step and refunds it on the final approach to a free
self-loop. A walk ending one step early keeps the deposit.

Three parallel tails show when a sink begins charging. The arrival step
charges the previous state. Later steps can take totals beyond signed
64-bit limits. A separate comparison pairs a free fixed point with a
three-state cycle whose total charge per lap is zero.

The smallest workload by step count needs just four literal moves despite
having 6,000 states. Indexing the whole graph can waste work here.

Run `python3 -IBS -bb check.py`. The checker independently replays each
query, skipping full laps only after observing a repeated state.
