# Reusing edited prefixes when a change never converges

A prefix read asks for the state after the first k items in their current order. A replacement changes one item. All answers must survive later edits. Consider a paragraph of single-column words. Changing its first word to width 40 shifts every subsequent line break. Even if the same two layouts keep returning, a comparison with only the last layout can force a complete replay each time.

The reusable technique is to cache **how a span acts on an incoming state**. Keep the cheap prefix representation while changes die out locally. When propagation persists, switch to a segment tree and remember several possible inputs per span, or a formula valid for every input. The tree structure, finite-state tabulation and max-plus composition are established techniques. The choice of what to store depends on the transition.

## Short repairs and deferred writes

The starting point is bounded prefix repair. A min-heap gives the earliest changed position and a set coalesces repeated edits there. A read repairs only marks before its endpoint. Unmarked edges map their recorded predecessor to their recorded successor, so the first marked edge starts with the correct state. Replaying through an equal successor restores this invariant up to the next independent mark. If the read stops mid-repair, mark the next edge. Writes to the unread tail need no repair.

For wrapping, the projected-column method lets equal columns reconnect even when the line changes. Record each break before testing column equality. A byte per word and the sum of these flags give the final line count. For an interior read, count flags on the shorter side. Subtracting the stored suffix from the stored total cancels even stale flags beyond the read.

After 16 consecutive different states with more cached work requested, the engine drops these prefixes and reissues the current read from the edited data. Wrapping also switches before interior counts would cumulatively scan more than 64 times the item count in bytes. Both thresholds are implementation choices. No future event is consulted.

## Persistent changes

A leaf contains up to eight consecutive items. Decompose a prefix into aligned subtrees in order and scan at most seven trailing items directly. A full read can include the clipped last leaf. A node beginning at zero always receives the same initial state and needs just its concrete result. Elsewhere the stored object describes a transfer.

* **Wrapping** uses the incoming column as the key. Store the outgoing column and number of new lines. Feed the left column into the right child and add line counts. Only reached columns need entries.
* **Blending** uses three independent tables of byte inputs. Changing a colour component with unchanged opacity leaves the other two trees valid. Rounding takes place after every dab. For incoming intensity c, target x and opacity a, the increment is `((x-c)*a + 127)//255`. For positive a this is zero exactly when `abs(x-c) <= 127//a`. A transparent dab admits every c. Intersect these intervals over a leaf, then across children. Every c in the intersection remains fixed throughout the span, including inputs never queried before. Outside it the engine computes the actual rounded result and caches that point. The intersection may miss values that change and later return.
* **Printing and binding** use the max-plus transfer from the square-root block method. For incoming times p and b, a span returns `(max(p+u,f), max(b+v,p+w,g))`. For one job with release r and durations x and y, the coefficients are `(x,y,x+y,r+x,r+x+y)`. Substituting a left transfer into a right one with coefficients X, Y, Z, R, S gives `(u+X,v+Y,max(w+Y,u+Z),max(f+X,R),max(g+Y,f+Z,S))`. This gives constant work per internal node for exact integer arithmetic. If a time is outside the plain integers, the engine switches to an ordered valid-prefix scan before reassociating any additions involving it.

Each complete node entry was built from both children. A write clears the affected leaf and its ancestors, stopping at the first absent node. A later read can therefore use only entries built from unchanged items. Combining the two correct child transfers in order proves correctness by induction. All returned states are immutable tuples.

The same representation could track completed records in an editor for delimited text with quoted fields. The lexical state, including a pending quote or carriage return, determines the next state and an additive record count. Absolute record numbers can change through the entire file without entering the cache key.

## Work and limits

Let N be the item count, U the number of edits, Q the number of reads, B the leaf size and H the height plus one. Before indexing, first visits cost at most N transitions. Each repair consumes a mark or creates a continuation at the read boundary. This costs at most 16 transitions per consumed mark plus heap maintenance. Copying a tuple on the first write, releasing prefixes, checking remaining integer times and allocating the tree can each cost linear work.

For indexed integer inputs, let S be 1 for printing, 41 for wrapping or 3 times 256 for blending. Each node can fill at most S point entries between invalidations. Each edit retires at most one path per affected component. Charging child lookups to parent fills and top-level lookups to reads gives total indexed work of order `S * (N + U * (B + H)) + Q * (B + H)` with ordinary dictionary and fixed-size arithmetic costs. This includes leaf visits, certificate construction, invalidation and release. Space is of order `N + Q + S * ceil(N/B)`. Integer sizes still matter. A single cold read can scan the full prefix. The ordered fallback for fractional times can reprocess an entire suffix per edit.

After a full indexed read of an overloaded print queue, one edit followed by another full read requires rebuilding at most one leaf and one path. The square-root block alternative may visit a square-root number of blocks. For short runs, its smaller setup or eager scalar repair may win. This engine pays for a failed repair before indexing and may rebuild a previously scanned prefix.

The alternating example in `check.py` starts with 512 words of width one, reads all of them, then alternates the first width between 40 and one for 32 edits, reading all words each time. After the first position the column cycles are offset by one word in a period of 20. No positive prefix has matching columns. A hand count gives 33 × 512 = 16,896 word transitions for each of full recomputation, valid-prefix replay, bounded repair and eager projected-column repair. Here the initial read and failed repair cost 512 + 16. The first two indexed layouts each visit 512 words. The remaining 30 each visit eight words because the other subtrees have both inputs cached. The total is 1,792 word transitions. The indexed reads also make 2 × 127 + 30 × 13 = 644 node visits and 31 edits each retire seven nodes. These counts exclude allocation, hashing, tuple conversion and other interpreter costs. They give no elapsed-time comparison.

A contrasting input uses a changing opaque head followed by 60 pairs of white and black dabs at opacity one. Their fixed intervals are disjoint. Low channel inputs increase by one per pair and remain distinct across the 40 trials. Most spans must visit their children for each new input. Three separate traversals, certificate checks and table storage then add work over a simple RGB pass.

## Verification

Run `check.py` with the reviewed original module followed by the reviewed rival module as its two arguments. It checks complete ordered answers and nested types for seeds 1 and 2, partial reads, cancellations, affected and unaffected channels, clipped blocks, large integer times and forced propagation.

All five implementations agreed on 99 jobs with 8,754 replies per implementation. A separate precision probe uses nine print jobs with durations 0.1 and 0.05, then changes the first printing duration to 0.2. The square-root block implementation returned final times `(1.0, 1.05)` while direct evaluation and the ordered fallback returned `(0.9999999999999999, 1.0499999999999998)`. This discrepancy concerns binary floating-point inputs. The integer transfer proof uses associative addition.
