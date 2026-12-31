# Storage for two-row selection replays

A keyboard test selects each two-element subset of an n-row list, lower index first. Focus starts at row zero and returns there after each selection. Selecting row i takes i downward presses and one confirmation. The suite saves a separate replay after every press, including both confirmations. Each file stores a fixed header and all events so far. The total counts bytes before compression or filesystem overhead.

For one-based positions a and b, the sequence has L = a + b events. It contributes L headers and L(L + 1)/2 stored events. Let S and Q be the sums of positions and squared positions respectively. Each position appears in n − 1 pairs. Across pairs, L sums to (n − 1)S and L² sums to (n − 2)Q + S². Substitution gives the fixed arithmetic formula in `specialist`. Lists with fewer than two rows contribute zero.
