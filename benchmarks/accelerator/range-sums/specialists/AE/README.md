# Counting timelapse preview bytes

This specialist assumes the generated start, cut and end ordering and expression structure. It reads the boundary count n, frames per interval f and byte widths from the inputs. Fewer than three boundaries give zero bytes.

Let a and b be the clip lengths in intervals. The unused boundaries before, inside and after the clips form four gaps of sizes start, a−1, b−1 and n−1−end. These nonnegative counts sum to n−3. Stars and bars gives C(n,3) headers.

Marking one left interval splits a−1 into two nonnegative parts in exactly a ways. Thus left lengths sum to C(n+1,4), as do right lengths. Marking both sides gives C(n+2,5) for the sum of products. Multiply lengths by f for timestamps and products by f² for grid cells.

Factoring leaves one exact division by 120. The operation count stays constant, though integers grow. Large checks use finite differences and independent power sums grouped by span.
