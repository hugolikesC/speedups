# Directed reachability with two-sided searches

Equal endpoints need no edges. Repeated pairs share one answer. Small
batches use forward searches, delaying construction of the reverse graph.
A shared source or target can settle many requests in one traversal.

For larger groups, search both ways from a pivot. A source that reaches
the pivot connects to every target reachable from it. Along any directed
path, membership in the forward set can only begin and membership in the
reverse set can only end. This rules out impossible transitions. Unresolved
pairs with equal labels stay inside one region. The other unresolved pairs
differ in one bit, so their paths stay within their two endpoint regions.

Individual searches expand the side with fewer pending edges. An intersection
proves reachability and exhaustion disproves it. Storage is linear in vertices,
edges and requests. Poor pivot splits can leave many separate searches,
each potentially visiting the whole graph. Partitioning stops after 16 levels.
