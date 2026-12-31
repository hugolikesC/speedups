# Summing short runs by column

For up to sixteen indices, the solver visits each expression node at most once. Integers stay scalar until a column needs them. Binary operations connect iterators with Python’s built-in map, so a chain of arithmetic can feed the final sum without storing every intermediate column. A single index uses scalar arithmetic throughout.

An integer adjustment and branch swap reduce six comparisons to two. A conditional with literal answers selects them directly. Other conditions build a small mask. A uniform mask skips one subtree. A mixed mask evaluates both columns, which can waste work when expensive branches apply rarely.

Inputs must already be valid. The method needs no roots or polynomial expansion. Arithmetic work still grows with the number of indices.
