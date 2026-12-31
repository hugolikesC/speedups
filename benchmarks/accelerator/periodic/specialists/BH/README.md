# Charging listening time to rotating racks

The state holds three player counts, three rack usage totals and two gallery totals in player-seconds. The first three positions represent Maps, Models and the cleaning desk. A rack takes its players and usage total to the next position after each slot. Gallery totals stay in place.

The rack rotation repeats after three slots and the clip program after four. A rack returns to a gallery three slots later, one clip phase earlier in the repeating program. Over twelve slots each rack therefore hears every clip in each gallery once. The solver multiplies these sums by the number of complete blocks.

For a partial block, group slots by their position in each three-slot round. Each group has at most four durations in reverse cyclic order. With nine or more slots left, subtract the missing durations from one complete block. Multiply each rack’s durations by its own count, credit both ledgers and rotate the final rack positions.

The calculation takes constant space and a fixed bound on integer operations. It assumes this particular rotation and four-step program.
