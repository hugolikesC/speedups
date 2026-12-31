# Queue distances for ticket holders and guests

At a venue check-in desk each ticket holder may bring one guest. The planner considers every holder count from zero through n minus one and every permitted guest count once. Each person walks from a marked position to the desk. The first mark is a fixed distance from the desk and the others are evenly spaced. Both distances and the total use millimetres.

Write C(a,b) for the number of ways to choose b items from a. A queue of length L contributes L copies of the front distance and C(L,2) intervals. For h holders, L ranges from h to twice h. Summing over those lengths gives 3 C(h+1,2) front distances and C(2h+1,3) minus C(h,3) intervals. The latter equals 7 C(h+1,3) plus C(h+1,2). Summing over h yields the factored formula in the specialist.

This aggregate weights count pairs equally. It omits attendance probabilities, queue bends and physical capacity limits.
