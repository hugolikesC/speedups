# Summing heat flow over independent choices

This specialist accepts application D’s fixed formula and leaves the expression argument unread. The first three tables contain houses (length L, width W, height H, glazing G), packages (wall U, window V, roof R, slab S) and intervals (indoor I, outdoor O, ground T, hours h). Each choice contributes

    h × (((2(L+W)H − G)U + GV + LWR)(I−O) + LWS(I−T)).

First sum h(I−O) and h(I−T) across intervals to get A and B. Independently sum each package column. With these column totals replacing U, V, R and S, each house contributes

    2AU(L+W)H + A(V−U)G + (AR+BS)LW.

Distributivity permits these substitutions because each house occurs with every package and interval. Products of dimensions and duration-weighted temperature differences stay within their original rows.

Each table needs at most one pass. If both temperature sums vanish, the total is zero. Duplicates count separately. Unused trailing tables multiply the total by their lengths. Changing the formula or column order requires a new derivation.
