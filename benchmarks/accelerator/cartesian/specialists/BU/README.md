# Blue pigment across ceramic glaze trials

The specialist assumes CO's fixed expression and three tables in the order below. It accepts the expression for interface compatibility and does not inspect it. Other formulas require a different solver.

A tile row gives width, height, margin and label area. Sum (width − 2 × margin) × (height − 2 × margin) − label area to obtain A. A profile row gives base, drain, top and runoff. Sum base − drain into B and top − runoff into T. A blend row gives base concentration, base share, top concentration and top share. Sum each concentration times its corresponding share into P and Q respectively.

Each trial picks one independent row per table. Distributing over these choices gives A × (B × P + T × Q) picograms. Products within rows preserve correlations. Duplicate rows retain their multiplicity.

Each table needs at most one pass and the solver keeps a fixed number of integers. A zero thickness sum removes that coat's blend calculation. If the combined pigment factor vanishes, the tile scan is unnecessary.
