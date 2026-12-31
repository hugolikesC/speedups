# Counting missing viewport pixels from four run lengths

Each axis has two runs with the same center. The generated base parabola has leading coefficient minus one and integral roots. Its positive run excludes both roots, giving their separation minus one frame, clamped at zero.

A negative second discriminant means no extra shift. Otherwise, completing the square bounds the absolute doubled distance from the center by the integer square root of that discriminant. Only distances matching the doubled center's parity occur. Equality counts.

Two runs overlap by half the sum of their lengths minus the distance between their centers, clipped between zero and the shorter length. Four intersections give the total cached height remaining during each horizontal shift. Charging vertical losses across the full width first counts each missing pixel once.

The calculation uses at most four integer square roots and no frame storage. It assumes all active frames lie inside the clip, as the generator guarantees.
