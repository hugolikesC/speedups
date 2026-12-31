# Weighted ranges with a rolling wavelet matrix

Scan windows of at most 16 rows directly. Also scan when the remaining windows together cover at most twelve times their enclosing span. These setup thresholds are heuristics.

For larger batches, reject key intervals outside the observed range and use weight prefixes for intervals covering every key. The remaining bounds divide keys into half-open bands. Both outer regions share the highest code because no remaining request selects either. A lookup table assigns codes on narrow domains. Wider domains use sorted bounds and binary search.

At each bit, stable partitioning keeps each side of a window contiguous. Prefixes count zero-bit rows and sum their signed weights. If the current bit of a bound is set, every zero qualifies. Add that side and follow the ones. Otherwise follow the zeros. Subtracting the lower result from the upper selects exactly the requested bands.

Each level visits all indexed rows and probes. Reusing buffers across at most 16 levels keeps storage linear.
