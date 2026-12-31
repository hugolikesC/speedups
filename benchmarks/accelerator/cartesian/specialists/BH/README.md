# Grain harvest from three independent tables

This specialist assumes the fixed BT expression and does not inspect the expression argument. The tables contain plots (a, s, b, h), planting plans (t, g, w, e) and seasons (r, d, u, l), in that order. Write q = 100 − l. Each choice contributes

    a q [b + g + u − w(s + r − t)² − h(d + e)]

For plots, accumulate area times each of 1, s, s², b and h. For seasons, accumulate q times each of 1, r, r², d and u. Products of those sums give the weighted first and second moments of s + r across plot and season pairs, including the cross term.

Expanding the water penalty leaves plan sums of w, wt and g − wt². Sum e separately for heat exposure. Terms independent of the plan occur once per plan. Each table needs one pass and a fixed number of exact integer accumulators. Duplicate rows contribute separately. An empty table gives zero.
