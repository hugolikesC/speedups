# Line visits across incoming links

The left table supplies pages and the right table supplies link counts. For each pair with equal document IDs in field zero, multiply the line count and incoming link count in field three.

If both ID sequences match and increase strictly, a positional sum suffices. Otherwise the solver adds weights by ID on the shorter side. Multiplying each lookup by the opposite weight preserves every duplicate pairing. Compact ID ranges use an offset array. Sparse IDs use a map. Expected time is linear in the combined lengths and storage is linear in the shorter length.

Each indexed weight has magnitude at most 16,384,000,000. Each pair contributes at most one trillion. The positional sum covers at most 16,384 pairs. Other subtotals cover at most 9,223,372 possible pairs, keeping every partial sum within signed 64 bits. Arbitrary-precision integers combine batches and multiply single-key totals.
