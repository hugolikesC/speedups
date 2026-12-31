# Skipping complete depot tours

The generator numbers each circuit consecutively from its depot. The first edge back to the depot closes the circuit. Optional yards lead through inspection to loading in two steps.

The specialist answers up to two steps directly. For sparse batches it retains the most recently requested circuit. Following two edges from a backward link guarantees a circuit position. Finding the return edge and building local prefix sums takes at most 36 stops per circuit, including the possible extra stop.

At one request per six states, a heuristic switches to indexing all circuits on the first longer request. Inspection has offset −1 and yards have offset −2 relative to loading. Their time prefixes subtract the corresponding transfer costs from the depot prefix.

Adding the step count to the offset and dividing by the circuit length gives complete turns and a final position. Elapsed seconds equal complete turns times circuit cost plus the prefix difference. Both paths take linear time overall.
