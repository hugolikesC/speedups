# Reading a bounded integer schedule

The reader scans the state into a 16-element buffer to learn dimension d. A matrix needs d + 1 opening brackets and at least 2(d + 1)² bytes including its following separator. If two matrices cannot fit, the reader skips the bracket count. Otherwise a byte count determines bounded storage. A separate structural check consumes every required row, separator and closing bracket.

Jobs with one or two rows keep values and slice headers in a single object. Larger jobs use three backing arrays. Slice capacities end at logical boundaries, so appending cannot overwrite a neighbor.

A single digit followed by a delimiter takes a short path. Other numbers reject leading zeros and check each prefix before another decimal shift. Even the largest permitted prefix times ten plus nine fits in a signed 64-bit integer. Negative zero is accepted.

Work is linear in input bytes. Only this fixed JSON shape is supported.
