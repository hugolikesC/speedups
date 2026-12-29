# Two dictionaries and one expansion

For each large tuple, the mapper samples both ends and adjacent pairs across the middle. A distinct sample skips grouping at that stage. Otherwise, grouping requires at least one duplicate position in eight. Exact equality checks allow replaying a constant or short cycle.

Dictionaries retain first occurrence order while map and zip fill their values. Different inputs can share one prepared answer. When both stages group, those answers fill the input dictionary before expansion to all positions. Large irregular expansions use itemgetter.

Saved calls must cover table setup and storage for the prepared tuple. Sampling can miss reuse. For 4,096 distinct inputs, let preparation yield distinct positive integers on the first and last 64 positions and the first two positions of each interior group of 64. All 3,844 remaining positions can yield zero without detection.
