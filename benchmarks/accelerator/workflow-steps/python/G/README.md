# Following weighted paths from requested states

A single request uses constant space. Successive blocks double in length until the walk finishes or returns to a block’s first state. A return gives both the cycle length and its signed cost. Whole laps then require one multiplication.

Batches answer short walks directly. Longer walks index new states in forward order, recording costs before each step. A path ends at a cycle or joins a previously indexed path. Each path stores the distance and cost to a common cycle reference. Subtracting two such costs gives the exact cost between states, even with negative edges.

Each path has one shortcut. Two equal shortcut lengths and a new edge combine into lengths 3, 7, 15 and so on. Crossing many joins takes logarithmic time. Other indexed answers take constant time.

For n states and q requests, expected time is O(n + q log(n+1)) and space O(n + q). Indexing can explore beyond a moderate request’s endpoint.
