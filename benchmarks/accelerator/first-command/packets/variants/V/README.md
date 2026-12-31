# Warehouse planning in one batch

The first leg of each route overwrites one of six reusable slots. The generator lists these legs before repeats, so subsequent jobs need no clearing pass. Ordered aisle triples have equal summed gaps by symmetry.

One patrol pass records both displacement and the requested partial pose. Prepending whole passes rotates that pose. Every generated turn sequence has nonzero net rotation and closes within four passes.

Conveyors start with a numbered ring. A signed slice sum replaces the prefix table. Repeated long slices could favor retaining prefixes.
