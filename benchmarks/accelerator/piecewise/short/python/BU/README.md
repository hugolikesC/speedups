# Short cost totals with scalar and varying terms

For zero through sixteen positions, visit each needed expression node once. Keep constant terms as integers. Varying terms supply their values in index order through lazy arithmetic iterators. A scalar paired with an iterator repeats only as needed. A zero factor can discard the other stream.

Each condition compares exact integer values at its active indices. A uniform decision visits one branch. For mixed decisions, pass each varying branch its selected indices and advance only the chosen iterator at each position. Equal scalar answers collapse back to one integer.

The solver assumes valid, pure expressions. Comparisons still take work per active index. Deeply nested splits allocate masks and index lists, which can outweigh the saved traversal.
