# Exact walk totals from a reverse forest

Short walks run directly within a shared linear work budget. For isolated requests, successively doubled blocks look for a return to the block's first state. One observed lap gives its length and signed cost. A bounded version checks for small cycles before allocating an index on sparse jobs.

Longer batches follow previously unseen states from requested starts. Each new path ends on an existing route or discovers a cycle. Reversing only the edges outside cycles forms trees rooted at cycle positions.

An iterative traversal keeps the ancestors of the current state and their costs to the root. A walk ending on this path needs one stack lookup and a subtraction. Longer walks pay the tail, then use whole laps and cycle prefix sums. Pending requests share a list per start and retain their original output slots.

Time and storage are O(n + m). Sparse requests that escape the initial search still pay for arrays covering every state.
