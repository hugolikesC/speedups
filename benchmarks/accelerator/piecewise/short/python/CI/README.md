# Short sums with a fixed branch value

The solver assumes a validated integer tree and at most sixteen indices. For one or two indices it follows the selected paths directly. Longer sums pass the active indices down the tree. Integer comparisons reduce to equality or an inclusive upper bound by swapping alternatives and adjusting for strictness.

When one alternative is a literal, its contribution is the literal times the count of excluded indices. Only the remaining indices enter the other alternative. A zero alternative also lets a product skip the other factor on those indices.

General products still need aligned values. A split there can allocate lists and interleave both answers. Those costs can outweigh the savings on simple trees.
