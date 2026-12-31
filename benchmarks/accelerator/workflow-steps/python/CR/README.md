# Reusing a cycle from different entry points

A single walk saves a state and its running cost at doubling checkpoints. Returning to that state reveals a whole lap. Short requests in a batch also avoid building an index. Their combined step budget grows linearly with states and requests.

For longer walks, the solver appends unseen states to one list and records the cost before each departure. Subtracting two such totals gives the exact charge within a run. A repeated state closes a cycle or joins an earlier run. Each join adjusts the cycle offset and cumulative cost for the new starting point. Division by the period counts complete laps and gives the final position on the shared cycle.

A walk crossing several joins can end before reaching the cycle. An iterative traversal from cycles toward leaves keeps one ancestor per depth for these requests. Even one such request can trigger this extra pass. The solver takes linear time and space in states plus requests, including the ordered answers.
