# Exact costs for overlapping walks

Each step charges the state it leaves. Short walks run directly. Cycles of length one and two have immediate formulas. Sparse batches can extend a single saved path, answering by prefix differences and whole laps. Replacing paths has a budget of one quarter of the graph, so discarded work plus the last path stays linear.

For the remaining requests, follow successors from each unvisited start. Cut the edge closing each new cycle. An explicit stack traverses the resulting trees backwards, recording each ancestor and the cost to the cut. A walk ending within the stack needs one ancestor lookup and a subtraction. Longer walks continue around the original cycle. Build its prefix sums only on demand, then charge whole laps and the remainder.

Expected time and space are O(states + requests). Python integers preserve signed totals. The tree traversal can allocate state arrays and explore farther than a medium walk needs. Run `python3 -IBS -bb check.py` for verification.
