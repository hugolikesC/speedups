# Sampling two stages before grouping

A sample of adjacent and widely spaced input keys guides the first grouping decision. For large batches, the second decision uses prepared values from two short windows at the start and midpoint. Those values go straight into the result stream. Two lazy slices share an iterator, skipping each window once and preparing the missing spans in order.

When both stages have distinct keys, only the samples need extra storage, proportional to the square root of the batch size. With enough evidence of repetition, a dictionary evaluates each distinct key once at that stage. Long clusters can share one lookup per run during expansion. Exact equality determines reuse.

Two uniform headers followed by unique records can fool both windows. The run path then builds nearly one entry per position, adding linear storage and grouping work to cheap conversions.
