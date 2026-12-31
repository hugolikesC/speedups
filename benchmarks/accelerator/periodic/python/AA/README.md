# Jumping through repeated affine updates

Short runs apply each step directly. For longer runs the solver checks whether the entire schedule repeats a shorter block. It composes that block in order and saves the prefix needed after the last complete block. A single field admits the geometric sum formula.

For the block map F(x) = Ax + b, consecutive differences evolve by multiplication by A. So do second differences. Equal second differences at two positions therefore prove a cycle. Across each cycle of width h, every first difference gains the same drift vector. Each successive cycle adds h times that drift to the previous cycle’s displacement. Summing this arithmetic progression and adjusting the partial cycle gives the exact state.

The solver probes at most 2d + 4 blocks in dimension d. Longer cycles and higher polynomial growth can escape this test. It then squares the affine operator, applying selected powers to one vector. With period p and q repetitions, dense work takes O((p + log(q + 1)) d³) integer operations and O(d²) extra storage. Wider integers cost more.
