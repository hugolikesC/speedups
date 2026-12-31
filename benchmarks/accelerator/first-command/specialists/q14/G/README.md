# Counting ribbon pairs on a stage lattice

At row r and column c, label the bunch as one original strip, r row strips and c column strips. Write P for the number of ways to choose two of n positions. Each level has n² + 2nP = n³ strips. Every lower level paired with a higher one contributes one rise to both tails of each strip on the higher level.

Strip j has j predecessors. Each unordered pair in a bunch therefore contributes one stagger to each tail of the later strip. Pairing row strips with column strips gives P² pairs per level. The original and row strips give C(r+1, 2) pairs per attachment. Summing over rows gives C(n+1, 3) per column. Symmetry doubles this contribution.

A fixed number of integer operations gives total millimetres, including zero for an empty lattice. The count assumes a cubic frame and constant increments.
