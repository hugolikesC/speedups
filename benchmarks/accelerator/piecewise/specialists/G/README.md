# Kiln energy from two interval counts

The chamber costs one cold start and one warm allowance per later batch. Each batch also pays for a light load of shelves. Full loads add extra shelves only in the middle of the campaign.

For span s and threshold T, a batch x qualifies when (2x − s)² is at most s² − T. The integer square root gives the largest permitted distance in doubled coordinates. Round the lower endpoint upward to find the first qualifying batch. Reflection about the midpoint gives the last. The count can be zero, including for a single firing.

Charge all shelves at the replacement rate, then add the price difference for shelves before the change. This requires one interval overlap. The shortcut assumes the given symmetric demand and one rate change. It uses one integer square root and a fixed number of operations.

Run `python3 -IBS -bb check.py path/to/workload.py` for literal comparisons and independent binary searches.
