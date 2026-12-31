# Counting weighted rows in overlapping windows

Equal requests share one answer. Short windows use direct scans. For each group of overlapping longer windows, a heuristic compares their total width with the cost of scanning their combined span and indexing the boundaries.

One shared key range needs only positional prefix sums. Otherwise the key bounds divide the number line into bins. A key on a boundary enters the bin to its right. If at most two requests cover any bin, each row goes directly to those requests for a position check.

For heavier overlap, a position sweep subtracts the prefix at the left edge from the prefix at the right. A histogram or Fenwick tree supplies each prefix. Multiplying the weight sum by a power of two larger than the span leaves room for the count, even with negative weights.

Space is linear. One long window can connect two busy regions and force a sweep across a nearly unused gap.
