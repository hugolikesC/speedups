# Festival planning in one pass

The first cart job that needs an index allocates two 40-slot lists. Later jobs overwrite the route and travel times in place. A fresh position map exposes only entries written for that job. Single trips of at most twice the map size walk directly. This cutoff is a heuristic.

The calculation uses consecutive quote identifiers, triangular lead counts and alternating traversals whose widths grow by the initial frontage. It assumes one shared cart loop per map. Larger maps would need more space. No state survives the call.
