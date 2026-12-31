# Range summaries with bounded edge scans

Equal requests share an answer. Small batches and short windows use direct scans. When wider requests justify setup, the index covers their combined span. Subtracting two prefix sums gives the exact total. On monotone data the window endpoints supply both extrema.

Otherwise a sparse table stores extrema for runs of blocks whose lengths are powers of two. Two overlapping runs cover the complete blocks in a window. Overlap cannot change a minimum or maximum. A partial edge needs scanning only if its enclosing block could improve the answer. Windows without complete blocks use direct scans.

Larger blocks reduce setup for sparse requests. Keeping block size at least the bit length of the indexed span makes table construction and storage linear. Each indexed query may still scan two edge blocks. Nearly sorted data with occasional reversals can force frequent scans. Distinct short requests gain nothing from deduplication.
