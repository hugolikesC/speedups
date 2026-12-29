# Bulk lookup at two stages

Each stage needs one exact key type and a pure, total callback. A constant batch takes one calculation per stage. Pairs need no dictionary. Distinct inputs can still share a prepared value.

Above 64 positions, a prefix and equally spaced positions screen for repetition. With stride s, a period p leaving at least s positions of overlap must be visible. The first multiple of s at or above p matches a position in the prefix.

Tables require at least eight positions and a quarter redundant. Dictionary keys give the distinct arguments in insertion order. Updating values in that order leaves the keys intact. Lookup restores every occurrence, including false or empty answers.

This uses linear space. A batch can have unique sampled keys while all other positions share one expensive calculation. The screen then misses that reuse. Cheap unique work also pays for materializing the prepared tuple.
