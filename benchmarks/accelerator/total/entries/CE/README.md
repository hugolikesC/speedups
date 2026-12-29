# Expand only the final answers

A pair with equal prepared keys needs one finish call. A uniform batch uses tuple repetition. Larger jobs look for duplicate inputs in two slices. When the full input stays ungrouped, large jobs prepare those same slices and process the gaps lazily. Otherwise a prepared prefix can guide the decision. Every sampled result goes back into its original place.

A table survives only if grouping saves at least a fifth of the positions. Each dictionary keeps its original key order while its values become answers. Lookups feed the next table or the output tuple directly. Final values need no equality checks. Expected work and space are linear under ordinary hashing.

Sampling can miss cycles. For inputs 0 through 4095 reduced modulo 365, the sampled residues are 0 through 127 and 223 through 350. All 4096 finish calls run despite just 365 distinct keys.
