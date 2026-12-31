# Reusing weighted walks on the first call

For few distinct starts, follow each walk until its longest request or the first repeated state. A shared exploration budget limits duplicated work. If either budget runs out, switch to a shared index. Trivial walks need no dense index.

Follow each new start to a cycle or a previously recorded state. Store the visited states consecutively with prefix sums. At a merge, shift the new prefixes so the endpoint agrees with the older prefix. Subtracting adjusted prefixes now counts exactly the costs before the destination. Store the distance to the cycle separately from the entry position. Whole turns add the signed cycle total once per turn.

Queries crossing multiple merges and stopping before the cycle need an ancestor. An iterative reverse traversal keeps one ancestor per depth and fills the original answer slots.

Time and space are O(n + q) for n states and q requests. Overlapping prefixes can waste the initial budget. The shared index can follow a long tail beyond a short request.
