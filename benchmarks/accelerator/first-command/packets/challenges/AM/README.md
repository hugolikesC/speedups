# Changing the state size between requests

The longest batch alternates wide and narrow vectors through all sixteen dimensions. Each step rotates the vector and adds a fixed offset per position. Every full turn contributes the sum of those offsets to each field. The remaining steps contribute a consecutive portion of the offset list.

A sixteen-day schedule moves each daily addition with the same original field. Another schedule alternates a swap and a translation. Their order matters. Mixed batches also cover repeated table rows, empty queries, a zero-cost circuit and a single stop with a large negative total.

The checker uses literal short updates, matrix powers and doubled graph jumps. Invalid streams test a wrong row width, seventeen fields, a negative count and a nonexistent starting stop. Two failures occur on the final line. All four require rejecting the entire batch without printing earlier answers.
