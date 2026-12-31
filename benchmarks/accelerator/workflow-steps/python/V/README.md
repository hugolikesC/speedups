# Exact walk costs with one cut per cycle

The solver handles short walks directly and multiplies the charge for self-loops. Other queries sharing a start form a linked list in their output slots. Sparse batches can follow individual paths until the requested distance or a repeated state. A bounded search for short cycles can avoid allocating graph arrays.

For the remaining starts, the solver follows successors and cuts the edge that closes each cycle. Reversing the retained edges gives trees. An iterative traversal keeps the path from the root and each vertex's cost to reach that root. A walk ending on the path uses a depth lookup and subtraction. Longer walks reach the root, then use the cost of whole turns and a prefix of the original cycle. Python integers preserve signed totals.

With n states, separate searches take O(n) steps in total. The solver marks each remaining reachable state once, scans each cycle and traverses each tree once. Expected time and space for q queries are O(n + q). Failed searches can trigger full array allocation when few states matter.
