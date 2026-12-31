# Forecasting book trolley trips

Each shelving round follows consecutive stops back to its desk. Intake paths also advance consecutively until they reach the lift, one move from the desk.

For an unindexed start, the solver finds the next turn and fills entries backwards to the desk or an indexed prefix. Entries record moves and departure costs to the desk. The desk stores one complete round.

On trips ending before the first desk visit, only the final move can jump to the lift. Subtracting the destination's stored cost gives elapsed time. Longer trips use division for whole rounds and subtraction for the final partial round.

This requires the generated numbering. Sections contain at most 212 stops, keeping signed path costs within 32 bits. Each result owns an independent integer that can grow beyond one word. Each stop is indexed at most once, giving linear work and storage in stops plus queries.
