# Single-step schedules at binary boundaries

Zero ticks preserve the input even when the step resets it. The dense one-tick case catches reads of partially overwritten fields.

A sixteen-stage delay line uses scrambled storage order. Each stage amplifies the previous deviation from one and changes its sign. The first increment reaches the last stage exactly at tick 16. Ticks 15 and 17 expose premature convergence and lost precision.

At ticks 127, 128 and 129, a sign-changing update has different odd and even phases. Each pair of steps adds 30 and 5 to the outer counters. The final unpaired step matters.
