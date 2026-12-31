# Signed stock volume at reporting boundaries

Each posting gives an item code, signed quantity, volume correction and posting day. Matching package records give three side lengths in micrometres. The correction applies once per match in cubic micrometres. An opening stock sample includes only earlier postings. Each report includes samples through its cutoff day. Sample weights count copies and a negative report sign subtracts a baseline. Duplicate rows contribute separately.

A cube with side 65,536 has volume 2^48. Moving 32,768 units reaches the signed 64-bit boundary. A correction can restore a representable answer after a product crosses it. Negating the minimum can also exceed the range. Further cases test cancellation across opposite item codes, a reversal on the sample day, repeated batches and an empty report list.

The checker reads the formula as a syntax tree and enumerates at most 24,576 candidate tuples using exact integers.
