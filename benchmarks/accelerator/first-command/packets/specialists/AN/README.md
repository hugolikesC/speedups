# One batch of theatre change estimates

The solver assumes the four fixed planning formulas and processes each request in order. For each of at most five carts it totals prop copies and handling seconds. A cue adds its travel time per copy and multiplies by the number of runs. Across all contiguous rehearsals of n changes there are n(n+1)/2 resets and n(n+1)(n+2)/6 individual changes.

Every stock update permutes the stations and adds signed offsets. Short schedules run directly. For longer runs the solver composes one period, totals offsets around each permutation cycle and slides the remaining window along that cycle. A saved prefix handles incomplete periods.

Only the last cue jumps backward. A reverse pass records distances and costs through that departure. Longer walks use complete laps and a suffix difference. Short walks follow at most 39 links. Arbitrary routing or nonpermutation stock updates would require different methods.
