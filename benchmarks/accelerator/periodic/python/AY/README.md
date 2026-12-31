# Starting each cycle at the final schedule position

Very short runs use simultaneous updates. A scalar recurrence uses a geometric sum. For longer vector runs, split the schedule into the requested partial prefix R and the remaining suffix T. With q complete periods, the result is R(TR)^q applied to the starting state, with composition read right to left. Associativity gives (RT)^q R even for resets. Build R backwards once, apply it, then substitute the suffix backwards into those same rows.

Probe at most 2d + 2 cycles in dimension d. Every positive-order state difference advances by the same linear map. A zero difference stays zero, allowing exact polynomial extrapolation. If first or second differences repeat after p cycles, the displacement over p cycles is respectively constant or linear in the starting position. Summing these displacements skips whole blocks.

Otherwise binary squaring finishes the run. For m steps per schedule, dense work takes O((m + log(q + 1)) d³) integer operations and O(d²) temporary integers. Unsuccessful probes add work. Larger integer products cost more.
