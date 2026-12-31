# Batched walks with signed departure costs

Short walks, self-loops and immediate two-state cycles have direct answers. Group remaining queries by start, using unfinished endpoint slots as links. Follow each unseen start until a marked vertex appears. A mark from this walk identifies a new cycle. Reverse only edges preceding the first marked vertex, leaving a forest rooted at cycle vertices.

Store a prefix sum around each cycle. During iterative depth-first traversal the active path holds one ancestor per depth and its cost to the root. A query ending on that path uses one indexed lookup and a prefix difference. Otherwise add the entry position to the remaining steps. The quotient counts cycle wraps and the remainder selects the endpoint. Subtracting the entry prefix accounts for partial laps.

Each vertex and query takes constant work overall. Time and storage are O(n + q). A short query can still expose a long tail. Simple path sums fit in 64 bits. The final product and signed correction use two words before populating independent big integers.
