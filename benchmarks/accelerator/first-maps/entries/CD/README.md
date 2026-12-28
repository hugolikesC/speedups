# Museum audio guide language counts

A museum catalogue stores a 32-bit publication mask per exhibit. Each bit represents one distinct language. A set bit means visitors can play that track. The catalogue needs a count for every exhibit in display order. A zero mask means no tracks are available. For example, a mask of 5 has bits 0 and 2 set, so the exhibit offers two languages.

The scalar operation counts set bits. The batch implementation passes the integer method directly to map and collects a tuple. On plain integers this calls the same operation once per position while skipping the Python wrapper. It preserves duplicates and requires no index or state from an earlier batch.

The synthetic inputs walk the space of masks modulo 2 to the power 32. Both the seed multiplier and the stride are odd, so distinct allowed seeds produce distinct starting masks and the walk takes a full cycle to repeat. This gives distinct inputs even at 8,192 exhibits. The walk covers combinations of languages without modelling their popularity.

The batch still visits every position and allocates the full result. A long run of identical masks could instead share a single count through tuple repetition. For a tiny batch the cost of creating the map and result can dominate the count itself.
