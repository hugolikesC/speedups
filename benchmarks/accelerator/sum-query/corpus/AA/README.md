# Total line visits from incoming links

How many lines would a reviewer read by following every distinct directed link and checking its entire destination each time? A 40-line document with three incoming links contributes 120 line visits. A document with no incoming links contributes zero. The measure assumes a full review on every visit. It cannot predict reading time or how often readers actually follow links.

The query matches document IDs in pages and counts, then multiplies line count by incoming link count. The specialist indexes the shorter table. If IDs repeat, it rebuilds the index with a sum for each ID. Multiplying that sum by each matching value in the other table preserves every pair’s contribution. Missing IDs contribute zero. Storage scales with distinct indexed IDs.
