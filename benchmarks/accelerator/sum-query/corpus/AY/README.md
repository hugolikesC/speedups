# Source lines read during a link audit

A checker locates each outgoing link by scanning the entire source document once per link. How many lines does it read across the collection? The unit is one visit to one source line. A source with 80,000 lines and four outgoing links contributes 320,000 visits. Incoming links add no scans. This model assumes complete reads even when a link appears near the beginning.

The query matches page records to link counts by document ID. The specialist indexes the shorter table. If a repeated ID reduced the dictionary size, it rebuilds the index by summing every value for each ID. It multiplies each row in the other table by its matching total. This counts all matching pairs, including duplicate records, without storing or visiting the pairs individually.
