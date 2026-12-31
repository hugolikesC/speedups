# Bin retrieval on a parts carousel

Three carriers travel from the loading hatch to the retrieval hatch. The first three fields count bins on the nearest, middle and farthest carriers. The remaining fields record bins retrieved, occupied bin-seconds and elapsed seconds since reporting began.

One tick covers the wait and advance to the next stop. Each pick list repeats four to seven stops with specified durations and incoming loads. The first stop allows ten extra seconds for the operator. All bins aboard contribute to occupancy for the entire interval. At its end the nearest carrier unloads, the others advance and a newly loaded carrier enters.

Each initial load contributes to retrieval once and to occupancy for at most 66 seconds. Each tick adds at most 528 bin-seconds. Transformation coefficients stay bounded and totals grow at most linearly. The model assumes complete unloading, uninterrupted operation and a ready supply of bins.
