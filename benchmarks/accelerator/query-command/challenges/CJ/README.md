# Oversized inventory lots outside the result

A stock row gives a code, square side and height in millimetres, and piece count. Multiplying the square area by height and count gives cubic millimetres. Signed posting quantities add or reverse lots. The correction query compares measured and reference areas. The dimensions deliberately reach the input limits.

Each query contains a lot whose volume exceeds the signed 64-bit range and which participates in no complete match. Some lots fail a strict comparison at equality. Others have a matching link but no route, or a job without a permit. Identical links still contribute separately.

Computing volumes before filtering can trigger unnecessary overflow handling. Even accepted terms can exceed the range and then cancel. The checks enumerate complete row choices, confirm each unused large lot and distinguish the representable negative limit from its positive opposite.
