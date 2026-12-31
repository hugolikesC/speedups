# Total excess incoming links

Each left page contributes its incoming link count minus each strictly smaller right count. Only the fourth field matters. Duplicate rows contribute separately.

For a compact right range, a histogram becomes a lookup table of total gaps. Moving from x to x + 1 adds one for every right count at or below x. This takes linear time and space. Swapping tables and negating both counts preserves the directed gap when only the left range is compact.

For wide overlapping ranges, sorting puts left entries first at ties. Each uses the count and sum of preceding right entries. Below 2,048 combined rows, comparison sorting takes O(n log n) time. Two radix passes handle larger inputs in linear time and space.

Gaps and shifted keys never exceed 2,000,000. Prefixes cover at most 16,384 rows. Even multiplying 2,000,000 by 16,384 squared gives only 536,870,912,000,000, so signed 64 bits suffice throughout.
