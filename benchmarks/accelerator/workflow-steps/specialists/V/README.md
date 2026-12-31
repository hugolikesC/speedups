# Counting café service seconds across queue resets

Stage numbers advance by one until a queue resets. A counter's first run repeats from its beginning. Each following group order jumps into that regular run. The specialist reads these boundaries directly from the successor tuple.

For a walk from x that reaches an exclusive run end b, the first b−x steps cost the difference of the prefix sums at b and x. The walk resumes at the reset destination. Add its offset within the regular run to the remaining steps and divide by the period. Whole turns contribute their full cost. The final prefix difference removes any stages before the entry point.

Short walks run directly. Sparse requests scan at most two runs to find both cycle boundaries. A counter has at most 67 tickets. Up to 56 repeat, each with at most six stages. Dense requests share a linear index with constant work per query. The method depends on this consecutive numbering.
