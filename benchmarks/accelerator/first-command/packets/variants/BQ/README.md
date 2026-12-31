# Boat depot reports

Fleet reports write up to four outstanding batches directly into the result tuple, avoiding a temporary list and a second summation. Each batch comes from the repeating departures or the initial fleet. Subtracting these boats from the conserved fleet size gives ready stock.

For one or two shuttle queries, summing short slices avoids a prefix table. Longer reports share cumulative costs. This cutoff is a heuristic. The method assumes a numbered circuit, consecutive tariff codes and at most five fleet fields. Lesson totals use symmetry of the four scheduling gaps.
