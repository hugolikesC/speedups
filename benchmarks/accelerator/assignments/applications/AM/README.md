# Counting seats on either side of a central aisle

An auditorium layout starts with a short rectangular section and widens toward the rear. The planner needs separate seat counts for the two wings. Each tick places the next row, adds its seats to the two running totals and prepares the following row.

The first two fields count seats in the next row. The next two specify seats to add on each side after placing it. Swapping these increments alternates which wing gains the extra seat. The last two fields include all previously placed seats, including the rectangular section.

Over two rows both wings grow by the sum of the increments. Row widths grow linearly and cumulative counts grow quadratically. After t rows each increment contributes at most t(t − 1)/2 to any cumulative coefficient, within 99 bits through 10¹⁵ ticks.

The model assumes uninterrupted widening without obstructions or width limits.
