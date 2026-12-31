# Listening totals in twelve-slot blocks

The three museum racks move from Maps to Models to cleaning and back. The two gallery clips repeat every four slots. Each rack visits a given gallery every third slot, advancing three positions through the four clip choices. Four such visits cover every choice exactly once. After twelve slots both the racks and the schedule return to their initial positions.

For each complete block, multiply each rack size by the sum of both galleries’ clip durations. Each gallery earns its own duration sum times the combined player count. For the remaining zero to eleven slots, charge the two occupied racks before moving them with their updated usage.

This shortcut assumes the generated rotation and four clip pairs. Each counter gains at most 24 × 222 player-seconds per slot. Even 10¹⁵ slots plus 518,400 prior player-seconds fit signed 64-bit arithmetic. The result uses eight separately mutable big integers. Work and storage are bounded independently of the horizon.
