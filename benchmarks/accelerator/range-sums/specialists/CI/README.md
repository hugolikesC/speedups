# Counting onboard seconds by journey symmetry

Number the n legs from zero. For a trip from first leg i through last leg j, the mean running time per leg is the initial time plus the half increment times (i + j). Reflect the trip across the line. Its endpoints become n − 1 − j and n − 1 − i. The two trips have equal length and their endpoint sums average n − 1. This also holds for a trip that reflects onto itself.

Each leg ridden corresponds to a nondecreasing triple of positions giving the first leg, the leg being counted and the last leg. This gives n(n+1)(n+2)/6 contributions. Subtract one per trip to count intermediate stops, giving n(n+1)(n−1)/6.

The specialist reads the three timing parameters from the supplied expression and combines both totals before one exact division. This uses a fixed number of integer operations. The formula assumes the designated linear timetable, uniform dwell times and equal weighting of every forward journey.
