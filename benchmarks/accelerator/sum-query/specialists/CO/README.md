# Pricing fitted frames with contrasting trim

Canvas field 2 must equal frame field 0. Trim field 1 must differ from frame field 1. Keys determine eligibility even when dimensions disagree. Every duplicate counts.

Subtract each colour's trim totals from overall totals to obtain the eligible count n, doubled rate sum r and fitting fee sum f. For canvas budget b and width plus height s, a frame costing p including mounting contributes n×(b−p) − r×s − f. This holds for signed integers.

One frame needs only two scans. With fewer frames than canvases, sum n, r and n×p + f by frame size, then apply those coefficients to each canvas. Otherwise group canvas counts, budgets and spans by size. For repeated sizes and colours, precompute a constant and price multiplier per pair. Include one default for unlisted colours. If the pair count exceeds one quarter of the frame count, calculate each frame directly from the summaries.

Assuming constant average dictionary costs, expected work and worst-case auxiliary storage are linear in total input rows. Each call builds its own tables.
