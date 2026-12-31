# Range summaries with variable-width tree leaves

Each distinct window is answered once. Windows of up to 16 values use
direct scans. Longer windows also use scans if their combined length is
at most twice their enclosing span.

Otherwise, the solver chooses a block width to balance setup against edge
scans. If all query endpoints fit the leaf budget, consecutive endpoints
define the leaves. Otherwise the tree uses equal blocks and each query
scans at most two partial blocks.

Each binary split stores extrema for left suffixes and right prefixes.
The highest differing bit of the first and last complete leaf indices
selects the split. The two summaries cover exactly those leaves. A single
leaf supplies its own extrema. Subtracting prefix totals gives the sum.

The width caps leaf count times depth at span plus query count, keeping
storage linear. Scattered endpoints and little overlap can leave too few
savings to cover setup.
