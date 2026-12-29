# Expanding runs of shared keys

This method assumes pure, total callbacks and a single exact primitive key type per stage. Short batches use nested maps. For larger batches, adjacent pairs sampled across the tuple suggest whether to cache complete conversions. When the inputs look fresh, the method prepares them once and samples the resulting keys instead.

Scattered repeats use a local `functools.cache` for the final stage. Long clusters use `groupby` to look up one answer per run and repeat it in order. A short cycle or constant batch must pass a full equality check before expansion. Sampling affects strategy only.

With distinct integers, identity preparation and `abs` as the final operation, there is nothing to share. Sampling and storing all prepared keys add work. Misleading samples can also trigger unnecessary caching. Auxiliary space is linear in batch length.

Run `python3 -B -S check.py` for differential checks.
