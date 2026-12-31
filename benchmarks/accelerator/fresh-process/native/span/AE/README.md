# Offline range summaries with linked monotone stacks

Group long requests by their last complete block of 16 integers. Sweep these blocks from left to right. A difference of block prefix sums gives the interior sum. Scan the two partial ends directly and combine all three summaries.

For minima, keep blocks on a stack in increasing order of their minimum, allowing ties. Each live entry points backward to its predecessor. When a smaller minimum arrives, pop larger entries and redirect their links forward to the new block. Any range starting at a popped block and ending at or beyond its replacement can safely discard the larger minimum. Following forward links from the first complete block therefore finds the minimum. Jumping over alternate links shortens later searches. Bitwise complement reverses signed order for maxima.

Storage is linear. Scattered requests can leave unused gaps in the sweep. Short ranges and batches with little block reuse use direct scans.
