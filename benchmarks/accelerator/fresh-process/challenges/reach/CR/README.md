# Reachability across bit boundaries

A batch may assign one bit to each distinct source or target. Losing a final partial word or confusing an ID with its assigned bit can change reachability. These cases vary endpoint counts around powers of two, shift the order of first appearances and sometimes repeat requests before the final new ID.

Each lane runs through several layers. Internal cycles and duplicate edges stay within a lane. Only the first layer permits lateral moves, either up, down or nowhere.

In apart-129-129, source 129 reaches target 1921 and source 257 reaches target 2049. Swapping those targets makes both answers false. All four IDs have the same low seven bits. The smallest graph also checks that a vertex reaches itself without an edge.
