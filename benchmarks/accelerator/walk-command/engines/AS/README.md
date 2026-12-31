# Answering workflow queries with a shared path

A walk from an unindexed start stops at the first marked state. Its own mark identifies a new cycle. An older mark joins an existing route. Reversing just the edges before that meeting point forms trees rooted at cycle vertices. Queries with the same start share a list of original answer positions.

An iterative traversal keeps the current path from each cycle vertex. A query ending on this path needs one ancestor lookup and a difference of departure sums. Longer walks reach the cycle. Adding the entry position to the remaining steps gives a quotient counting wraps and a remainder locating the destination. Two cycle prefixes correct for the starting and ending positions.

Time and storage are O(states + queries). Short walks can bypass indexing, but a single longer request can still trigger a full traversal. Simple paths cost at most 2×10¹¹ in magnitude. Two 64-bit limbs handle repeated laps and signed corrections. Each answer owns its integer storage. The maximum magnitude is 10²¹.
